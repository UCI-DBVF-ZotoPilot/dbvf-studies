"""Detectors and pose: LED constellation (difference image -> blobs -> labels -> IPPE) and
AprilTag (OpenCV aruco or pupil-apriltags -> 4 corners -> IPPE)."""
import itertools

import cv2
import numpy as np

from .markers import LED_LAYOUT, TAG_FAMILIES, similarity_fit_rms

_PERMS = {k: np.array(list(itertools.permutations(range(len(LED_LAYOUT)), k))) for k in (4, 5)}


# ---------------------------------------------------------------- pose
def solve_ippe(obj_pts, img_pts, K):
    """Planar PnP (IPPE). Returns (R, t, reprojection RMS px) of the better of IPPE's two
    solutions, or None. IPPE needs >= 4 coplanar points with z = 0 in the object frame."""
    obj = np.asarray(obj_pts, np.float64).reshape(-1, 1, 3)
    img = np.asarray(img_pts, np.float64).reshape(-1, 1, 2)
    n, rvecs, tvecs, errs = cv2.solvePnPGeneric(obj, img, K, None, flags=cv2.SOLVEPNP_IPPE)
    if n == 0:
        return None
    i = int(np.argmin(np.ravel(errs)))
    R, _ = cv2.Rodrigues(rvecs[i])
    return R, tvecs[i].ravel(), float(np.ravel(errs)[i])


def heading(R):
    """Yaw of the payload as the drone sees it: direction of the payload's x-axis projected
    onto the camera's image plane. Unaffected by a wrong tilt (IPPE's flip ambiguity)."""
    return np.arctan2(R[1, 0], R[0, 0])


def similarity_yaw(obj_xy, img_pts, K):
    """Yaw from a 2-D similarity fit between the marker layout and the normalised image points
    x = K^-1 [u v 1]. For a level payload the image is an exact scaled, rotated copy of the
    layout, so the rotation of the best fit (complex least squares, z = sum(conj(a) b) /
    sum(|a|^2)) is the yaw. Needs no tilt, so IPPE's tilt ambiguity cannot leak into it."""
    obj = np.asarray(obj_xy, float)[:, :2]
    p = np.asarray(img_pts, float)
    x = np.column_stack([(p[:, 0] - K[0, 2]) / K[0, 0], (p[:, 1] - K[1, 2]) / K[1, 1]])
    a = obj - obj.mean(0); b = x - x.mean(0)
    z = (np.conj(a[:, 0] + 1j * a[:, 1]) * (b[:, 0] + 1j * b[:, 1])).sum()
    return float(np.angle(z))


def tilt(R):
    """Angle between the payload normal and the camera axis, degrees."""
    return np.degrees(np.arccos(np.clip(abs(R[2, 2]), -1, 1)))


def pose_errors(R_est, t_est, R_true, t_true):
    """Lateral (camera x/y) and height (z) error in metres, yaw error in degrees."""
    dt = t_est - t_true
    yaw = np.degrees((heading(R_est) - heading(R_true) + np.pi) % (2 * np.pi) - np.pi)
    return float(np.hypot(dt[0], dt[1])), float(dt[2]), float(yaw)


# ---------------------------------------------------------------- LED constellation
def find_blobs(diff, thr, max_area=400, keep=12, border=12):
    """Connected components above thr -> sub-pixel centroids and flux of the `keep` brightest.

    Sub-pixel centroid = intensity-weighted mean position, sum(w_i x_i) / sum(w_i), over a
    window around each blob, with weights w = signal minus a local background so the window
    edge does not drag the estimate toward the window centre."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats((diff > thr).astype(np.uint8), connectivity=8)
    if n <= 1:
        return []
    flux = np.bincount(lab.ravel(), weights=np.clip(diff, 0, None).ravel().astype(np.float64), minlength=n)
    flux[0] = 0
    x, y, w, h, area = stats.T
    H, W = diff.shape
    bad = (area > max_area) | (np.maximum(w, h) > 3 * np.minimum(w, h) + 2)   # big or streaky
    bad |= (x < border) | (y < border) | (x + w > W - border) | (y + h > H - border)
    flux[bad] = 0
    out = []
    for i in np.argsort(-flux)[:keep]:
        if flux[i] <= 0:
            break
        x, y, w, h = stats[i, :4]
        x0, y0, x1, y1 = max(x - 2, 0), max(y - 2, 0), min(x + w + 2, W), min(y + h + 2, H)
        win = diff[y0:y1, x0:x1].astype(np.float64)
        bgv = np.median(np.concatenate([win[0], win[-1], win[:, 0], win[:, -1]]))
        wts = np.clip(win - bgv, 0, None)
        s = wts.sum()
        if s <= 0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        out.append(((wts * xx).sum() / s, (wts * yy).sum() / s, s))
    return out


def register_shift(on, off):
    """Global image shift between two frames (phase correlation at half resolution).
    Removes most of the camera's frame-to-frame rotation before differencing; in flight the
    gyro could supply this instead."""
    a = cv2.resize(on, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA).astype(np.float32)
    b = cv2.resize(off, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA).astype(np.float32)
    (dx, dy), _ = cv2.phaseCorrelate(b, a)
    return 2 * dx, 2 * dy


def label_constellation(blobs, max_cands=10, tol=0.05):
    """Pick the subset of blobs and the labelling that best matches LED_LAYOUT up to a 2-D
    similarity (near-nadir view, tilt <= ~10 deg). Brute force over every subset of the
    brightest blobs and every labelling of it. Returns (layout indices, image points)."""
    if len(blobs) < 4:
        return None
    blobs = sorted(blobs, key=lambda b: -b[2])[:max_cands]
    pts = np.array([[b[0], b[1]] for b in blobs])
    for k in (5, 4):  # prefer 5-point solutions; fall back to 4 only if 5 fails
        if len(pts) < k:
            continue
        subs = np.array(list(itertools.combinations(range(len(pts)), k)))   # (S, k)
        perms = _PERMS[k]                                                    # (P, k)
        r = similarity_fit_rms(LED_LAYOUT[perms][None], pts[subs][:, None])  # (S, P)
        si, pi = np.unravel_index(np.argmin(r), r.shape)
        if r[si, pi] < tol:
            return perms[pi], pts[subs[si]]
    return None


def detect_leds(on, off, K, mode="diff", k_sigma=6.0):
    """mode 'diff': ON frame minus OFF frame (cancels the static background).
    mode 'single': ON frame alone, near-saturation threshold (works only with a filter).
    Returns dict(R, t, reproj, pts, idx) or None."""
    if mode == "diff":
        dx, dy = register_shift(on, off)
        off_r = cv2.warpAffine(off, np.float32([[1, 0, dx], [0, 1, dy]]), (off.shape[1], off.shape[0]),
                               flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        d = on.astype(np.int16) - off_r.astype(np.int16)
        sub = d[::4, ::4]  # robust noise (MAD) from every 4th pixel: same statistic, 16x cheaper
        sigma = 1.4826 * np.median(np.abs(sub - np.median(sub))) + 0.5
        thr = k_sigma * sigma
    else:
        d = on.astype(np.int16)
        thr = 240
    blobs = find_blobs(d, thr)
    lab = label_constellation(blobs)
    if lab is None:
        return None
    idx, pts = lab
    obj = np.column_stack([LED_LAYOUT[idx], np.zeros(len(idx))])
    sol = solve_ippe(obj, pts, K)
    if sol is None:
        return None
    R, t, err = sol
    if err > 1.5 or t[2] <= 0:
        return None
    return dict(R=R, t=t, reproj=err, pts=pts, idx=idx, sign=1)


# ---------------------------------------------------------------- AprilTag
def accept_tag(det):
    """False-positive filter: accept only codes decoded with zero bit errors (hamming 0).
    In tests every false tag16h5 hit had 2 bit errors. The decision margin is NOT used: it
    scales with image contrast, so a darker exposure rejected true tags (margin 27 vs 84).
    aruco reports no bit errors, so its detections pass unfiltered."""
    return det[2] <= 0


class TagDetector:
    """backend 'pupil' (the AprilTag 3 C library) or 'aruco' (OpenCV's re-implementation).
    Both return corners in the order of markers.tag_object_corners."""

    def __init__(self, family, backend="pupil", decimate=1.0, threads=1):
        self.family, self.backend = family, backend
        if backend == "pupil":
            from pupil_apriltags import Detector
            self.det = Detector(families=TAG_FAMILIES[family][2], nthreads=threads, quad_decimate=decimate,
                                quad_sigma=0.0, refine_edges=1, decode_sharpening=0.25)
        else:
            p = cv2.aruco.DetectorParameters()
            p.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
            p.minMarkerPerimeterRate = 0.01  # allow tags down to ~13 px wide
            self.det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(TAG_FAMILIES[family][0]), p)

    def __call__(self, img):
        """-> list of (id, corners (4, 2), hamming errors or -1, decision margin or -1)."""
        if self.backend == "pupil":
            out = []
            for d in self.det.detect(img):
                # pupil-apriltags order, checked on rendered upright tags: TR, TL, BL, BR.
                # Its coordinates also put pixel centres at +0.5 (OpenCV: at integers).
                c = np.asarray(d.corners)[[1, 0, 3, 2]] - 0.5
                out.append((int(d.tag_id), c, int(d.hamming), float(d.decision_margin)))
            return out
        corners, ids, _ = self.det.detectMarkers(img)
        if ids is None:
            return []
        return [(int(i), np.asarray(c).reshape(4, 2), -1, -1.0) for i, c in zip(ids.ravel(), corners)]


# ---------------------------------------------------------------- blink transitions
def led_excess(img, pts, r_in=2, r_out=6):
    """Mean over LEDs of (peak in a small box) - (median of the surrounding ring)."""
    vals = []
    H, W = img.shape
    for x, y in pts:
        xi, yi = int(round(x)), int(round(y))
        if not (r_out <= xi < W - r_out and r_out <= yi < H - r_out):
            continue
        box = img[yi - r_out:yi + r_out + 1, xi - r_out:xi + r_out + 1].astype(np.float32)
        core = box[r_out - r_in:r_out + r_in + 1, r_out - r_in:r_out + r_in + 1]
        ring = np.concatenate([box[0], box[-1], box[:, 0], box[:, -1]])
        vals.append(core.max() - np.median(ring))
    return float(np.mean(vals)) if vals else 0.0


def detect_transition(new, old, K):
    """+1 if the LEDs turned on between `old` and `new`, -1 if off, 0 if neither / unsure.
    The constellation must appear in the difference image AND the LEDs must really be dark in
    the 'off' frame (two ON frames can leave difference crescents from misregistration)."""
    for sign, a, b in ((1, new, old), (-1, old, new)):
        r = detect_leds(a, b, K)
        if r is None:
            continue
        on_ex, off_ex = led_excess(a, r["pts"]), led_excess(b, r["pts"])
        if on_ex > 3 * max(off_ex, 2.0):
            return sign, r
    return 0, None
