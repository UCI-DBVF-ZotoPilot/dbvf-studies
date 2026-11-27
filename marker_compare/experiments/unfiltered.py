"""Unfiltered camera: code gating against glints, LED wavelength and LED power (REPORT section 11).

Each job renders one 1.2 s, 100 FPS sequence and runs every detector on the SAME frames:
  - 'old':  the pair detector of the main study (detect.detect_transition on each frame pair,
            brightest 12 blobs, no history);
  - K = 1..4: per-candidate code gating (mc/gating.py). K = 1 means "any event", using all blobs.

Scene: the payload with its blink code (random ID, free-running LED clock ±50 ppm, random
phase), camera sway, 30 glints (one third static, flickering and drifting; scene.GlintField),
MJPEG Q80. Empty sequences (no payload) measure false constellations. Glint stress: 100 and
300 glints of the same mix, and 100 'sparkle' glints that all flicker.

Detection is scored in the frame where the LEDs are lit: frame k for 'turned on', k-1 for
'turned off' (the LEDs are visible only there).

A pose counts as correct if the bearing x true height is within 5 cm and the yaw within 10°.

usage: python -m experiments.unfiltered [--seqs 8] [--procs 6] [--set main|filter]
writes results/unfiltered.csv (one row per sequence and detector) and
       results/unfiltered_poses.csv (one row per correct pose: lateral and yaw error).
"""
import argparse
import csv
import os
import time
from collections import Counter
from multiprocessing import Pool

import numpy as np

from experiments import blink, sweep
from mc import camera, detect, gating, markers, radiometry, scene

N_FRAMES = 120
KS = (1, 2, 3, 4)
GROUNDS3 = ("grass", "concrete", "asphalt")


def render_sequence(cfg, rng, cam):
    """-> frames, LED state per frame, true (R, t) per frame, camera sway rotation per frame."""
    bg = sweep.background(cfg["ground"], rng)
    R, t = scene.random_pose(cam, cfg["h"], rng)
    filt = cfg["filt"]
    flux = 0.0
    if cfg["payload"]:
        flux = radiometry.led_contrast(cfg["I"], cfg["nm"], filt, cfg["ground"], cfg["h"], cam.fx) / 0.4 * cam.ground_dn10
    gain = radiometry.effective_reflectance(cfg["ground"], "none") / radiometry.effective_reflectance(cfg["ground"], filt)
    mix = (0, 1, 0) if cfg.get("sparkle") else (1, 1, 1)   # 'sparkle': every glint flickers
    glints = scene.GlintField(cam, np.random.default_rng(cfg["seed"] + 7), cfg["glints"], gain, mix=mix)
    t_exp = radiometry.exposure_s(cfg["ground"], filt)
    slots = markers.encode_id(cfg["id"])
    slot_s = markers.SLOT_FRAMES * sweep.FRAME_DT * (1 + rng.normal(0, 50e-6))
    phase = rng.uniform(0, len(slots) * slot_s)
    payload = sweep.LED_PAYLOAD if cfg["payload"] else scene.Payload(np.zeros((4, 4), np.float32), lid_m=0.01)
    w, rot = np.zeros(3), np.zeros(3)
    frames, states, truth, sway = [], [], [], []
    for k in range(N_FRAMES):
        w = 0.9 * w + rng.normal(0, np.radians(sweep.VIB_DEG_S) * np.sqrt(1 - 0.81), 3)  # AR(1) rate
        rot += w * sweep.FRAME_DT
        Rc = scene.rot_xyz(*rot)
        on = markers.led_state(slots, k * sweep.FRAME_DT, slot_s, phase) if cfg["payload"] else 0
        sig = scene.render_signal(cam, scene.camera_rotation_warp(bg, cam, Rc), cfg["ground"], filt, payload,
                                  Rc @ R, Rc @ t, flux * on)
        glints.render(sig, cam, Rc)
        glints.step()
        bl = cam.fx * np.hypot(w[0], w[1]) * t_exp
        frames.append(camera.sensor(sig, cam, rng, bl, rng.uniform(0, np.pi), 80))
        states.append(on)
        truth.append((Rc @ R, Rc @ t))
        sway.append(Rc)
    return frames, states, truth, sway


def check(sol_R, sol_t, pts, idx, R, t, K_cam):
    """-> (correct, lateral cm, yaw deg)."""
    ray = sol_t / sol_t[2] * t[2]
    lat = float(np.hypot(*(ray[:2] - t[:2]))) * 100
    ys = detect.similarity_yaw(markers.LED_LAYOUT[idx], pts, K_cam)
    yaw = float(np.degrees((ys - detect.heading(R) + np.pi) % (2 * np.pi) - np.pi))
    return (lat < 5 and abs(yaw) < 10), lat, yaw


def sequence(cfg):
    rng = np.random.default_rng(cfg["seed"])
    cam = camera.Camera()
    frames, states, truth, sway = render_sequence(cfg, rng, cam)
    # gyro: frame-to-frame rotation with 0.02 deg 1-sigma error per axis (ASSUMED; MEMS noise plus
    # camera-IMU timestamp jitter), mapped to the image as H = K R_rel K^-1
    g_rng = np.random.default_rng(cfg["seed"] + 3)
    Kinv = np.linalg.inv(cam.K)
    H_gyro = [None] + [cam.K @ scene.rot_xyz(*g_rng.normal(0, np.radians(0.02), 3)) @ sway[k] @ sway[k - 1].T @ Kinv
                       for k in range(1, N_FRAMES)]
    trans = [k for k in range(1, N_FRAMES) if states[k] != states[k - 1]]
    rows, poses = [], []

    def finish(det, ok_frames, wrong, members_or_ids, ms):
        r = dict(cfg, det=det, n_trans=len(trans), n_ok=len(ok_frames), n_wrong=wrong, ms_per_frame=ms)
        r["first_ok_ms"] = (ok_frames[0] * 10.0) if ok_frames else np.nan
        after = [k for k in trans if ok_frames and k >= ok_frames[0]]
        r["steady_rate"] = (sum(k in set(ok_frames) for k in after) / len(after)) if after else np.nan
        ids = members_or_ids
        r["id_ok"] = int(cfg["payload"] and cfg["id"] in ids)
        r["id_wrong"] = sum(i != cfg["id"] for i in ids)
        rows.append(r)

    # --- old pair detector
    t0 = time.perf_counter()
    signs, ok, wrong = [0] * N_FRAMES, [], 0
    for k in range(1, N_FRAMES):
        s, r = detect.detect_transition(frames[k], frames[k - 1], cam.K)
        signs[k] = s
        if r is None:
            continue
        # points come from the frame in which the LEDs are lit: k (turned on) or k-1 (turned off)
        good, lat, yaw = check(r["R"], r["t"], r["pts"], r["idx"], *truth[k if s == 1 else k - 1], cam.K)
        if good and k in trans:
            ok.append(k); poses.append(dict(cfg, det="old", lat=lat, yaw=yaw))
        else:
            wrong += 1
    st = [-1] * N_FRAMES
    for k in range(1, N_FRAMES):
        if signs[k]:
            st[k - 1], st[k] = (0, 1) if signs[k] == 1 else (1, 0)
    for k in range(1, N_FRAMES):
        if st[k] == -1:
            st[k] = st[k - 1]
    finish("old", ok, wrong, markers.decode_slots(blink.states_to_slots(st)),
           (time.perf_counter() - t0) * 1e3 / N_FRAMES)

    # --- code gating: one tracker pass, every K evaluated on the same candidates
    t0 = time.perf_counter()
    g = gating.Gater()
    ok = {K: [] for K in KS}; wrong = {K: 0 for K in KS}; members = {K: Counter() for K in KS}
    for k, f in enumerate(frames):
        hit = g.push(f, H_gyro[k])
        for K in KS:
            sol, _ = gating.gated_pose(hit, K, cam.K)
            if sol is None:
                continue
            good, lat, yaw = check(sol["R"], sol["t"], sol["pts"], sol["idx"], *truth[k + sol["frame"]], cam.K)
            if good and k in trans:
                ok[K].append(k); poses.append(dict(cfg, det=f"K{K}", lat=lat, yaw=yaw))
                members[K].update(sol["tracks"])  # how often each track was a constellation member
            else:
                wrong[K] += 1
    ms = (time.perf_counter() - t0) * 1e3 / N_FRAMES
    for K in KS:
        top = [tr for tr, _ in members[K].most_common(5)]
        ids = gating.decode_from_tracks(top, N_FRAMES) if top else []
        finish(f"K{K}", ok[K], wrong[K], ids, ms)
    return rows, poses


def jobs(n):
    J, seed = [], 70_000_000
    def add(glints=30, **c):
        nonlocal seed
        for _ in range(n):
            seed += 1
            J.append(dict(c, seed=seed, id=int(seed % 256), glints=glints))
    for g in GROUNDS3:
        # wavelength comparison at 200 mW/sr (also the K comparison at 9.144 m, 630 nm)
        for nm, filt in ((630, "none"), (660, "none"), (850, "none"), (660, "bp660")):
            for h in (6.0, 9.144, 12.0):
                add(led=f"{nm}{'' if filt == 'none' else '+' + filt}", nm=nm, filt=filt, I=0.2, h=h, ground=g, payload=True)
        # power sweep at 9.144 m, unfiltered red (200 mW/sr comes from above)
        for nm in (630, 660):
            for I in (0.005, 0.01, 0.02, 0.05, 0.1):
                add(led=str(nm), nm=nm, filt="none", I=I, h=9.144, ground=g, payload=True)
        # empty scenes: any pose is a false constellation
        for filt in ("none", "bp660"):
            add(led="empty", nm=0, filt=filt, I=0.0, h=9.144, ground=g, payload=False)
        # glint stress for the K comparison: denser glints, and 'sparkle' (all glints flicker)
        for n_gl, sp in ((100, False), (300, False), (100, True)):
            add(led="630", nm=630, filt="none", I=0.2, h=9.144, ground=g, payload=True, glints=n_gl, sparkle=sp)
            add(led="empty", nm=0, filt="none", I=0.0, h=9.144, ground=g, payload=False, glints=n_gl, sparkle=sp)
    return J


def jobs_filter(n):
    """What a later 660 nm bandpass buys with the same beacons: low power, and dense glints."""
    J, seed = [], 80_000_000
    for g in GROUNDS3:
        for I, n_gl in ((0.001, 30), (0.002, 30), (0.005, 30), (0.01, 30), (0.2, 300)):
            for _ in range(n):
                seed += 1
                J.append(dict(led="660+bp660", nm=660, filt="bp660", I=I, h=9.144, ground=g, payload=True,
                              seed=seed, id=int(seed % 256), glints=n_gl))
    return J


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seqs", type=int, default=8)
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--set", default="main", choices=["main", "filter"])
    a = ap.parse_args()
    J = jobs(a.seqs) if a.set == "main" else jobs_filter(a.seqs)
    t0 = time.time()
    with Pool(a.procs, initializer=sweep.init_worker) as p:
        out = p.map(sequence, J, chunksize=1)
    rows = [r for o in out for r in o[0]]
    poses = [r for o in out for r in o[1]]
    tag = "" if a.set == "main" else "_filter"
    for name, data in ((f"unfiltered{tag}.csv", rows), (f"unfiltered{tag}_poses.csv", poses)):
        keys = sorted({k for r in data for k in r})
        with open(os.path.join(sweep.OUT, name), "w", newline="") as f:
            w = csv.DictWriter(f, keys)
            w.writeheader()
            w.writerows(data)
    print(f"unfiltered: {len(J)} sequences in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
