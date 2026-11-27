"""Per-candidate code gating for unfiltered LEDs.

Without a filter, a sunlit glint can be as bright as an LED. A single ON-OFF frame pair can't
tell them apart: a glint that happens to flicker between the two frames looks exactly like an
LED turning on. Glints, though, don't follow the blink code's *timing*.

The code (markers.py) is Manchester with 2-frame slots. Inside the data the LEDs hold a state
for 1 or 2 slots; the sync holds 3; where a word meets the next sync a run can reach 4 slots
(a final [0,1] followed by sync [1,1,1], or sync [0,0,0] followed by a first bit [0,1]). So every
interval between two transitions is 2, 4, 6 or 8 frames, and consecutive transitions alternate in
sign (on, off, on, ...). The LED clock is free-running
(±50 ppm), and over a few slots the drift is far below one frame, so the intervals are exact.

Pipeline, per frame k:
  1. Register frame k-1 onto frame k (gyro rotation, then phase correlation for the residual
     shift) and difference them.
  2. Events: blobs in +d (something turned on) and -d (turned off), above 6 sigma (MAD), that
     are really dark in their 'off' frame (no misregistration crescents).
  3. Track every event location across frames, carried by the same registration map. The gyro
     part, H = K R_rel K^-1, matters: an image-only translation misses camera roll, which moves
     points far from the centre by ~0.5 px per frame.
  4. A track's *chain* = number of consecutive events that obey the timing rule. A new event is
     valid if its sign is opposite to the track's last event and the gap is 2, 4, 6 or 8 frames;
     otherwise the chain restarts at 1.
  5. Only tracks with chain >= K that transitioned in frame k may enter the constellation
     labelling (detect.label_constellation), then IPPE.

Chance that a random flicker passes: for a glint that switches with probability q per frame,
the gap is n frames with probability q (1 - q)^(n-1). So P(gap in {2, 4, 6, 8}) is at most 0.33
(at q = 0.5). Passing K events needs K - 1 good gaps: <= 0.33, 0.11, 0.04 for K = 2, 3, 4. A
false constellation also needs >= 4 such glints in the same frame, in the right shape.
"""
import cv2
import numpy as np

from . import detect, markers
from .markers import LED_LAYOUT

VALID_GAPS = {markers.SLOT_FRAMES * n for n in (1, 2, 3, 4)}   # {2, 4, 6, 8} frames
ASSOC_PX = 4.0        # an event joins a track within this radius (< half the smallest LED spacing
                      # at 12 m, 10.7 px)
STALE_FRAMES = 10     # no event for longer than the longest run (8 frames) + slack: chain lost
DROP_FRAMES = 40


def frame_events(new, old, H_gyro=None, k_sigma=6.0, max_area=400, rule="dark", src_px=2.0, out=None):
    """Registered difference of two frames.

    Registration: warp the old frame by the gyro's rotation H_gyro (if given), then remove the
    remaining shift by phase correlation. The total map old -> new is H = T(shift) H_gyro. A
    translation alone cannot follow camera roll, and the matte-black lid's edge, 6 cm from the
    LEDs, then leaves crescents in the difference that merge with the LED blobs.

    Returns (H, events). Each event is (x, y, flux, sign, mx, my): (x, y) in the new frame;
    (mx, my) where the source was measured, in the frame in which it is lit (the new frame for
    'turned on', the old frame for 'turned off'). Pose uses (mx, my) with that frame's time."""
    W, Hh = old.shape[1], old.shape[0]
    Hg = np.eye(3) if H_gyro is None else H_gyro
    old_g = old if H_gyro is None else cv2.warpPerspective(old, Hg, (W, Hh), flags=cv2.INTER_LINEAR,
                                                           borderMode=cv2.BORDER_REPLICATE)
    dx, dy = detect.register_shift(new, old_g)
    if H_gyro is not None and np.hypot(dx, dy) > 3.0:
        # with a gyro the true residual is a fraction of a pixel; a large 'shift' means phase
        # correlation locked onto the blinking sources themselves (a dark, low-texture frame)
        dx = dy = 0.0
    H = np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1.0]]) @ Hg
    old_r = cv2.warpPerspective(old, H, (W, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    d = new.astype(np.int16) - old_r.astype(np.int16)
    sub = d[::4, ::4]
    thr = k_sigma * (1.4826 * np.median(np.abs(sub - np.median(sub))) + 0.5)
    if out is not None:            # let callers measure on the registered difference (Section 13)
        out["d"], out["thr"] = d, thr
    Hinv = np.linalg.inv(H)
    ev = []
    for sign, img, a, b in ((1, d, new, old_r), (-1, -d, old_r, new)):
        for x, y, f in detect.find_blobs(img, thr, max_area=max_area, keep=80):
            # Both rules reject the crescents that misregistration leaves between two frames in
            # which a source is equally lit (the source's excess barely changes between them).
            # 'dark' (LEDs): bright in its 'on' frame, dark in its 'off' frame.
            # 'change' (retroreflective tape, diffuse white when unlit and up to tens of pixels
            # wide): the excess over a ring must grow by >= 25% of its lit value, measured in a box
            # sized to the source (src_px = expected radius in pixels).
            if rule == "dark":
                on_ex, off_ex = detect.led_excess(a, [(x, y)]), detect.led_excess(b, [(x, y)])
                if on_ex <= 3 * max(off_ex, 2.0):
                    continue
            elif rule == "change":
                r_in = int(np.ceil(src_px)) + 1
                on_ex = detect.led_excess(a, [(x, y)], r_in, 3 * r_in + 2)
                off_ex = detect.led_excess(b, [(x, y)], r_in, 3 * r_in + 2)
                if on_ex - off_ex <= max(0.25 * on_ex, 6.0):
                    continue
            if sign == 1:
                mx, my = x, y
            else:  # back into the old frame, where the LED was lit
                q = Hinv @ np.array([x, y, 1.0])
                mx, my = q[0] / q[2], q[1] / q[2]
            ev.append((x, y, f, sign, mx, my))
    return H, ev


class Track:
    __slots__ = ("xy", "meas", "flux", "events", "chain", "last", "sw")

    def __init__(self, e, k):
        x, y, f, s, mx, my = e
        self.xy, self.meas, self.flux = np.array([x, y], float), (mx, my), f
        self.events = [(k, s)]
        self.chain = 1
        self.last = k
        self.sw = -10      # index of the last illuminator switch this track followed (known-phase mode)

    def add_known(self, e, k, sw):
        """Known-phase mode: the event has the expected sign at an illuminator switch. The chain
        grows if the track also followed the previous switch, else restarts at 1."""
        x, y, f, s, mx, my = e
        self.chain = self.chain + 1 if self.sw == sw - 1 else 1
        self.sw = sw
        self.events.append((k, s))
        self.xy, self.meas, self.flux = np.array([x, y], float), (mx, my), f
        self.last = k
        return True

    def add(self, e, k, ignore_weak_repeat=False):
        x, y, f, s, mx, my = e
        k0, s0 = self.events[-1]
        if ignore_weak_repeat and s == s0 and f < 0.5 * self.flux:
            return False   # a weak echo of the last step (sub-pixel misregistration), not a transition
        self.chain = self.chain + 1 if (s != s0 and k - k0 in VALID_GAPS) else 1
        self.events.append((k, s))
        self.xy, self.meas, self.flux = np.array([x, y], float), (mx, my), f
        self.last = k
        return True


class Gater:
    """Feeds frames one at a time; keeps tracks; returns gated candidates per frame."""

    def __init__(self, max_area=400, rule="dark", src_px=2.0, known_phase=False, assoc_px=ASSOC_PX,
                 ignore_weak=0.0):
        self.tracks = []
        self.prev = None
        self.k = 0
        # known_phase: the observer drives the light (an illuminator on the drone), so it knows
        # in which frames the light switched and in which direction (push(..., expect=+1/-1/0)).
        self.known_phase, self.n_switch = known_phase, 0
        self.last = {}             # last registered difference image and its threshold
        self.max_area = max_area   # largest blob accepted (px): extended retro patches at 1 m need more
        self.rule, self.src_px = rule, src_px
        # association / suppression radius: ASSOC_PX for separate sources; a cluster of sources
        # sharing one code and blurred together (the 50 mm beacon at altitude) needs its own size
        self.assoc = assoc_px
        # with a large radius, weak events (a glint or noise beside the cluster) can land on the
        # cluster's track; ignore events weaker than this fraction of the track's last event
        self.ignore_weak = ignore_weak

    def push(self, frame, H_gyro=None, expect=0):
        """H_gyro: 3x3 map of image points from the previous frame to this one, from the gyro
        (None: image registration only). Returns the tracks that transitioned in this frame."""
        k, self.k = self.k, self.k + 1
        if self.prev is None:
            self.prev = frame
            return []
        H, ev = frame_events(frame, self.prev, H_gyro, max_area=self.max_area, rule=self.rule, src_px=self.src_px,
                             out=self.last)
        self.prev = frame
        for tr in self.tracks:
            p = H @ np.array([tr.xy[0], tr.xy[1], 1.0])
            tr.xy = p[:2] / p[2]
            if k - tr.last > STALE_FRAMES:
                tr.chain = 0
        self.tracks = [t for t in self.tracks if k - t.last <= DROP_FRAMES]
        if self.known_phase:
            if expect == 0:
                return []                        # the light did not switch: nothing can be ours
            self.n_switch += 1
            ev = [e for e in ev if e[3] == expect]
            for tr in self.tracks:               # a track that missed the previous switch restarts
                if tr.sw < self.n_switch - 1:
                    tr.chain = 0
        hit, kept = [], []
        # strongest events first. Non-maximum suppression: an event within ASSOC_PX of a stronger
        # one in the same frame is dropped. This removes the fragments that MJPEG ringing leaves
        # around a saturated LED, and the second blob of a drifting glint (+ and - side by side).
        for e in sorted(ev, key=lambda e: -e[2]):
            x, y = e[0], e[1]
            if any(np.hypot(x - u, y - v) < self.assoc for u, v in kept):
                continue
            kept.append((x, y))
            best, bd = None, self.assoc
            for tr in self.tracks:
                if tr.last == k:
                    continue
                dd = np.hypot(tr.xy[0] - x, tr.xy[1] - y)
                if dd < bd:
                    best, bd = tr, dd
            if best is not None and self.ignore_weak and e[2] < self.ignore_weak * best.flux:
                continue
            if best is None:
                best = Track(e, k)
                best.sw = self.n_switch
                self.tracks.append(best)
            elif self.known_phase:
                best.add_known(e, k, self.n_switch)
            elif not best.add(e, k, ignore_weak_repeat=self.rule != "dark"):
                continue
            hit.append(best)
        return hit


def gated_pose(hit, K, cam_K, h_expected=None, h_tol=0.2):
    """Constellation pose from the tracks that transitioned now and have chain >= K.
    The LEDs switch together, so all members share the sign: points are taken in the lit frame,
    and 'frame' says which (0 = this frame, -1 = the previous one, for a 'turned off' event).
    Returns (dict(R, t, reproj, pts, idx, tracks, frame), n_candidates) or (None, n)."""
    cand = [t for t in hit if t.chain >= K]
    if len(cand) < 4:
        return None, len(cand)
    blobs = [(t.meas[0], t.meas[1], t.flux) for t in cand]
    lab = detect.label_constellation(blobs)
    if lab is None:
        return None, len(cand)
    idx, pts = lab
    used = [min(cand, key=lambda c: np.hypot(c.meas[0] - p[0], c.meas[1] - p[1])) for p in pts]
    signs = [tr.events[-1][1] for tr in used]
    if len(set(signs)) > 1:      # members disagree on on/off: not one constellation switching
        return None, len(cand)
    obj = np.column_stack([LED_LAYOUT[idx], np.zeros(len(idx))])
    sol = detect.solve_ippe(obj, pts, cam_K)
    if sol is None or sol[2] > 1.5 or sol[1][2] <= 0:
        return None, len(cand)
    R, t, err = sol
    # optional range check: the constellation's distance must agree with the rangefinder
    if h_expected is not None and abs(t[2] - h_expected) > h_tol * h_expected:
        return None, len(cand)
    return dict(R=R, t=t, reproj=err, pts=pts, idx=idx, tracks=used, frame=0 if signs[0] == 1 else -1), len(cand)


def decode_from_tracks(tracks, n_frames):
    """Blink ID from the constellation's own event history (all events, gated or not).
    A frame gets a transition sign if most member tracks saw one there; the LED state is held
    between transitions; runs become slots; markers.decode_slots finds the word."""
    votes = {}
    for tr in tracks:
        for k, s in tr.events:
            votes.setdefault(k, []).append(s)
    st = [-1] * n_frames
    need = max(1, len(tracks) // 2)
    for k in sorted(votes):
        v = votes[k]
        s = 1 if v.count(1) >= v.count(-1) else -1
        if v.count(s) < need:
            continue
        st[k - 1], st[k] = (0, 1) if s == 1 else (1, 0)
    for k in range(1, n_frames):
        if st[k] == -1:
            st[k] = st[k - 1]
    slots, k = [], 0
    while k < n_frames:
        j = k
        while j < n_frames and st[j] == st[k]:
            j += 1
        slots += [st[k]] * int(round((j - k) / markers.SLOT_FRAMES)) if st[k] != -1 else [-1]
        k = j
    return markers.decode_slots(slots[1:-1])
