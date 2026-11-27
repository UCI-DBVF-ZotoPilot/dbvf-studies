"""Retroreflective tape + drone illuminator, rendered 1.2 s sequences (REPORT section 12.1).

Payload: the matte-black lid with 5 round tape patches at the LED layout (markers.LED_LAYOUT).
In daylight the tape is diffuse white (rho 0.35). While the illuminator is on, it also returns
r x the ground level (mc/retro.patch_ratio: R_A at the observation angle atan(offset / h) and the
entrance angle; zero outside the beam).

Modes:
  'gated'      - the illuminator blinks the payload code on its own clock (2-frame slots, as the
                 LEDs did; no strobe sync needed). Detection: the code-gated ON-OFF pipeline,
                 K = 3, gyro registration, plus a rangefinder check (|t_z - h| < 20%).
  'continuous' - the illuminator is always on (or off: 0 W = the white dots as a passive printed
                 marker). Detection, single frame: local top-hat (frame - 15 px median) -> blobs
                 above 6 sigma -> labelling -> IPPE + rangefinder check.

Exposure: 'patch' (default) meters on the tape: its unlit level (diffuse + any retroreflected
sunlight) at 30% of full scale, or the ground at 30% if that is darker. 'ground': the ground at
30% of full scale, the auto-exposure of the main study; on dark asphalt the white tape then clips
even with the illuminator off, and a clipped patch adds nothing to the ON-OFF difference.
Beam: +/-30 deg by default, covering the field the payload uses (0.4 of the half-field + sway).
With +/-20 deg the payload can leave the beam.

Stressors (30 mixed glints always):
  'sun'   - sun behind the drone: the tape also retroreflects sunlight in every frame
            (retro.sun_ratio at alpha_sun);
  'water' - water under the drone mirrors the illuminator: 5 aligned + 15 rippling glints that
            switch WITH the illuminator, within 80 px of the image centre;
  'retro' - 10 stray retroreflectors (sign or vest patches) anywhere, switching with it;
  'dirt'  - R_A halved.
Empty sequences (no payload) count false constellations.

usage: python -m experiments.retro [--seqs 6] [--procs 6] [--set main|codebook]
"""
import argparse
import csv
import itertools
import os
import time
from multiprocessing import Pool

import cv2
import numpy as np

from experiments import sweep
from experiments.unfiltered import N_FRAMES, check
from mc import camera, detect, gating, markers, radiometry, retro, scene

GROUNDS3 = ("grass", "concrete", "asphalt")
BASE = dict(grade=retro.GRADES[0], P=10.0, beam=30.0, illum="850 nm", size=0.04, offset=0.02, ae="patch")
_pay = {}


def payload(size):
    """Black lid, white tape discs; emit mask = the discs (texture: 1 mm per pixel)."""
    if size not in _pay:
        tex = np.full((400, 400), radiometry.RHO_BLACK_TONER, np.float32)
        emit = np.zeros((400, 400), np.float32)
        for x, y in markers.LED_LAYOUT:
            c = (int(round((x + 0.2) * 1000)), int(round((y + 0.2) * 1000)))
            cv2.circle(tex, c, int(round(size * 500)), retro.RHO_TAPE_DIFFUSE, -1)
            cv2.circle(emit, c, int(round(size * 500)), 1.0, -1)
        _pay[size] = scene.Payload(tex, emit=emit)
    return _pay[size]


def illum_ratio(cfg, cam, R, t):
    """Retro signal / ground for this pose (0 outside the beam)."""
    ray = t / np.linalg.norm(t)
    off_axis = np.degrees(np.arccos(ray[2]))
    if off_axis > cfg["beam"]:
        return 0.0
    beta = np.degrees(np.arccos(abs(R[:, 2] @ ray)))
    return float(retro.patch_ratio(cfg["grade"], cfg["P"], cfg["beam"], cfg["illum"], float(np.linalg.norm(t)),
                                   cfg["offset"], beta, cfg["ground"], cfg.get("dirt", 1.0)))


def exposure_level(cfg, r_sun):
    """Ground level as a fraction of full scale (see module docstring)."""
    if cfg.get("ae", "patch") == "ground":
        return 0.30
    rho_g = radiometry.effective_reflectance(cfg["ground"])
    return min(0.30, 0.30 / (retro.RHO_TAPE_DIFFUSE / rho_g + r_sun))


def sequence(cfg):
    rng = np.random.default_rng(cfg["seed"])
    st = cfg.get("stress", "none")
    r_sun = retro.sun_ratio(cfg["grade"], cfg["alpha_sun"], cfg["ground"]) if st == "sun" else 0.0
    cam = camera.Camera(ground_level_fs=exposure_level(cfg, r_sun))
    bg = sweep.background(cfg["ground"], rng)
    R, t = scene.random_pose(cam, cfg["h"], rng)
    pay = payload(cfg["size"]) if cfg["payload"] else scene.Payload(np.zeros((4, 4), np.float32), lid_m=0.01)
    gl = scene.GlintField(cam, np.random.default_rng(cfg["seed"] + 7), 30)
    if st == "water":
        gl.add_sync(cam, rng, 5, centre=(cam.width / 2, cam.height / 2), radius=80, ripple=0.0)
        gl.add_sync(cam, rng, 15, centre=(cam.width / 2, cam.height / 2), radius=80, ripple=0.5)
    elif st == "retro":
        gl.add_sync(cam, rng, 10, ripple=0.0)
    t_exp = radiometry.exposure_s(cfg["ground"], "none")
    slots = markers.encode_id(cfg["id"])
    slot_s = markers.SLOT_FRAMES * sweep.FRAME_DT * (1 + rng.normal(0, 50e-6))
    phase = rng.uniform(0, len(slots) * slot_s)
    w, rot = np.zeros(3), np.zeros(3)
    frames, states, truth = [], [], []
    for k in range(N_FRAMES):
        w = 0.9 * w + rng.normal(0, np.radians(sweep.VIB_DEG_S) * np.sqrt(1 - 0.81), 3)
        rot += w * sweep.FRAME_DT
        Rc = scene.rot_xyz(*rot)
        Rk, tk = Rc @ R, Rc @ t
        on = 1 if cfg["mode"] == "continuous" else markers.led_state(slots, k * sweep.FRAME_DT, slot_s, phase)
        r_ill = illum_ratio(cfg, cam, Rk, tk) if (cfg["payload"] and cfg["P"] > 0) else 0.0
        sig = scene.render_signal(cam, scene.camera_rotation_warp(bg, cam, Rc), cfg["ground"], "none", pay, Rk, tk,
                                  emit_dn10=(r_sun + r_ill * on) * cam.ground_dn10)
        gl.render(sig, cam, Rc, illum_on=bool(on) and cfg["P"] > 0)
        gl.step()
        bl = cam.fx * np.hypot(w[0], w[1]) * t_exp
        frames.append(camera.sensor(sig, cam, rng, bl, rng.uniform(0, np.pi), 80))
        states.append(on)
        truth.append((Rk, tk))
    return frames, states, truth, cam, R, t


def max_blob_area(size, h, cam):
    d = size * cam.fx / h
    return int(max(400, 3 * np.pi * (d / 2 + 2) ** 2))


def run_gated(cfg, frames, states, truth, Rs, cam):
    trans = [k for k in range(1, N_FRAMES) if states[k] != states[k - 1]]
    g_rng = np.random.default_rng(cfg["seed"] + 3)
    Kinv = np.linalg.inv(cam.K)
    g = gating.Gater(max_area=max_blob_area(cfg["size"], cfg["h"], cam), rule="change",
                     src_px=cfg["size"] * cam.fx / cfg["h"] / 2, known_phase=True)
    ok, wrong, poses = [], 0, []
    for k, f in enumerate(frames):
        H = None if k == 0 else cam.K @ scene.rot_xyz(*g_rng.normal(0, np.radians(0.02), 3)) @ Rs[k] @ Rs[k - 1].T @ Kinv
        expect = 0 if k == 0 else int(np.sign(states[k] - states[k - 1]))   # the drone's own switching
        hit = g.push(f, H, expect)
        sol, _ = gating.gated_pose(hit, 3, cam.K, h_expected=cfg["h"])
        if sol is None:
            continue
        good, lat, yaw = check(sol["R"], sol["t"], sol["pts"], sol["idx"], *truth[k + sol["frame"]], cam.K)
        if good and k in trans:
            ok.append(k); poses.append(dict(cfg, lat=lat, yaw=yaw))
        else:
            wrong += 1
    after = [k for k in trans if ok and k >= ok[0]]
    return dict(cfg, n_trans=len(trans), n_ok=len(ok), n_wrong=wrong,
                first_ok_ms=ok[0] * 10.0 if ok else np.nan,
                steady_rate=(sum(k in set(ok) for k in after) / len(after)) if after else (0.0 if cfg["payload"] else np.nan)), poses


def sized_blobs(d, thr, a_exp, keep=12):
    """Blobs above thr whose area is 0.3-3x the expected patch area and roughly round; the
    brightest `keep`, with weighted centroids. The rangefinder height makes a_exp known."""
    n, lab, st, _ = cv2.connectedComponentsWithStats((d > thr).astype(np.uint8), connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if not (0.3 * a_exp <= area <= 3 * a_exp + 4) or max(w, h) > 2 * min(w, h) + 2:
            continue
        m = lab[y:y + h, x:x + w] == i
        wts = np.clip(d[y:y + h, x:x + w].astype(np.float64), 0, None) * m
        s = wts.sum()
        yy, xx = np.mgrid[y:y + h, x:x + w]
        out.append(((wts * xx).sum() / s, (wts * yy).sum() / s, s))
    return sorted(out, key=lambda b: -b[2])[:keep]


def single_frame(img, K, h, size):
    """Bright-spot detector for continuous illumination: local top-hat (frame minus a median
    larger than a patch), 6 sigma, size filter, labelling, IPPE, rangefinder check."""
    d_px = size * K[0, 0] / h
    ksz = int(max(15, 4 * d_px)) | 1
    med = cv2.medianBlur(img, ksz) if ksz <= 255 else cv2.blur(img, (ksz, ksz))
    d = img.astype(np.int16) - med.astype(np.int16)
    sub = d[::4, ::4]
    thr = 6 * (1.4826 * np.median(np.abs(sub - np.median(sub))) + 0.5)
    lab = detect.label_constellation(sized_blobs(d, thr, np.pi * (d_px / 2) ** 2))
    if lab is None:
        return None
    idx, pts = lab
    sol = detect.solve_ippe(np.column_stack([markers.LED_LAYOUT[idx], np.zeros(len(idx))]), pts, K)
    if sol is None or sol[2] > 1.5 or abs(sol[1][2] - h) > 0.2 * h:
        return None
    return dict(R=sol[0], t=sol[1], pts=pts, idx=idx)


def run_continuous(cfg, frames, truth, cam):
    ok, wrong, poses = 0, 0, []
    for k, f in enumerate(frames):
        r = single_frame(f, cam.K, cfg["h"], cfg["size"])
        if r is None:
            continue
        good, lat, yaw = check(r["R"], r["t"], r["pts"], r["idx"], *truth[k], cam.K)
        if good and cfg["payload"]:
            ok += 1; poses.append(dict(cfg, lat=lat, yaw=yaw))
        else:
            wrong += 1
    return dict(cfg, n_frames=len(frames), n_ok=ok, n_wrong=wrong,
                steady_rate=ok / len(frames) if cfg["payload"] else np.nan), poses


def job(cfg):
    frames, states, truth, cam, R, t = sequence(cfg)
    Rs = [Rk @ R.T for Rk, _ in truth]              # camera sway rotation per frame (Rk = Rc R)
    t0 = time.perf_counter()
    if cfg["mode"] == "gated":
        row, poses = run_gated(cfg, frames, states, truth, Rs, cam)
    else:
        row, poses = run_continuous(cfg, frames, truth, cam)
    row["ms_per_frame"] = (time.perf_counter() - t0) * 1e3 / N_FRAMES
    return row, poses


def jobs(n):
    J, seed = [], 95_000_000
    def add(**c):
        nonlocal seed
        for g in GROUNDS3:
            for _ in range(n):
                seed += 1
                J.append(dict(BASE, **c, ground=g, seed=seed, id=int(seed % 256)))
    for h in (1.0, 3.0, 6.0, 9.144, 12.0):                     # altitude, baseline 3 W
        add(part="altitude", mode="gated", h=h, payload=True)
    for P in (3.0, 20.0):                                        # power at 9.1 and 12 m (10 W = baseline)
        for h in (9.144, 12.0):
            add(part="power", mode="gated", h=h, P=P, payload=True)
    for grade in retro.GRADES[1:]:                               # tape grade
        for h in (9.144, 12.0):
            add(part="grade", mode="gated", h=h, grade=grade, payload=True)
    for h in (9.144, 12.0):                                      # 2 cm patches
        add(part="size", mode="gated", h=h, size=0.02, payload=True)
    for il in ("630 nm red", "white"):                           # illuminator colour
        add(part="illum", mode="gated", h=9.144, illum=il, payload=True)
    add(part="beam", mode="gated", h=9.144, beam=20.0, P=3.0, payload=True)  # 3 W in a narrower beam
    add(part="exposure", mode="gated", h=9.144, ae="ground", payload=True)  # ground-metered AE
    for st, extra in (("sun", dict(alpha_sun=5.0)), ("sun", dict(alpha_sun=15.0)), ("water", {}), ("retro", {}),
                      ("dirt", dict(dirt=0.5))):
        add(part="stress", mode="gated", h=9.144, stress=st, payload=True, **extra)
        if st != "dirt":
            add(part="stress", mode="gated", h=9.144, stress=st, payload=False, **extra)
    add(part="empty", mode="gated", h=9.144, payload=False)
    for P in (0.0, 10.0):                                        # continuous illumination / passive dots
        for h in (3.0, 9.144):
            add(part="continuous", mode="continuous", h=h, P=P, payload=True)
        add(part="continuous", mode="continuous", h=9.144, P=P, payload=False)
    add(part="continuous", mode="continuous", h=9.144, P=10.0, payload=True, stress="sun", alpha_sun=15.0)
    return J


def codebook_study(out):
    """How many distinguishable 5-patch layouts fit in 30 x 30 cm, and do they decode correctly?"""
    rng = np.random.default_rng(5)
    cam = camera.Camera()
    rows = []
    perms = np.array(list(itertools.permutations(range(5))))
    # observed residual budget: tilt <= 10 deg and pixel noise; unrectified also off-axis perspective
    for tau, label in ((0.05, "image as seen (off-axis perspective + tilt): tau 5%"),
                       (0.03, "rectified with the IMU attitude (tilt only): tau 3%")):
        for patch in (0.02, 0.04):
            book = retro.codebook(rng, tau, patch=patch, n_cand=8000)
            # decode test: perturb a sample of layouts as the camera would see them at 12 m, and
            # decode each by the nearest layout in the whole book
            errs = n = 0
            sample = rng.choice(len(book), min(300, len(book)), replace=False)
            for i in sample:
                P = book[i]
                for _ in range(1):
                    tilt = np.radians(rng.uniform(0, 10)); az = rng.uniform(0, 2 * np.pi)
                    Rm = scene.rot_xyz(tilt * np.cos(az), tilt * np.sin(az), rng.uniform(-np.pi, np.pi))
                    off = (rng.uniform(-1, 1, 2) * 0.4 * np.array([cam.width, cam.height]) / 2) / cam.fx * 12.0
                    if tau < 0.05:
                        off = np.zeros(2)               # rectified: as if seen from straight above
                    X = (Rm @ np.column_stack([P, np.zeros(5)]).T).T + np.array([off[0], off[1], 12.0])
                    uv = X[:, :2] / X[:, 2:] * cam.fx + rng.normal(0, 0.15, (5, 2))
                    d = similarity_all(book, uv[rng.permutation(5)], perms)
                    errs += int(np.argmin(d) != i); n += 1
            rows.append(dict(rule=label, tau=tau, patch_cm=patch * 100, layouts=len(book), trials=n,
                             decode_errors=errs))
            print(rows[-1], flush=True)
    # false constellations from stray retroreflectors that switch with the illuminator
    for n_stray in (5, 10, 20, 40):
        fp = 0
        for _ in range(4000):
            pts = rng.uniform([12, 12], [cam.width - 12, cam.height - 12], (n_stray, 2))
            lab = detect.label_constellation([(x, y, 1.0) for x, y in pts])
            if lab is None:
                continue
            sol = detect.solve_ippe(np.column_stack([markers.LED_LAYOUT[lab[0]], np.zeros(len(lab[0]))]), lab[1], cam.K)
            if sol is not None and sol[2] <= 1.5 and abs(sol[1][2] - 9.144) < 0.2 * 9.144:
                fp += 1
        rows.append(dict(rule=f"{n_stray} stray retroreflectors in view, random positions", tau=0.05, patch_cm="",
                         layouts=1, trials=4000, decode_errors=fp))
        print(rows[-1], flush=True)
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(out, "retro_codebook.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)


def similarity_all(book, uv, perms):
    """Distance from an observed point set to every codebook layout (best labelling each)."""
    return markers.similarity_fit_rms(np.array(book)[:, perms], uv[None, None]).min(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seqs", type=int, default=6)
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--set", default="main", choices=["main", "codebook"])
    a = ap.parse_args()
    if a.set == "codebook":
        codebook_study(sweep.OUT)
        return
    J = jobs(a.seqs)
    t0 = time.time()
    with Pool(a.procs, initializer=sweep.init_worker) as p:
        out = p.map(job, J, chunksize=1)
    for name, data in (("retro.csv", [o[0] for o in out]), ("retro_poses.csv", [r for o in out for r in o[1]])):
        keys = sorted({k for r in data for k in r})
        with open(os.path.join(sweep.OUT, name), "w", newline="") as f:
            w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(data)
    print(f"retro: {len(J)} sequences in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
