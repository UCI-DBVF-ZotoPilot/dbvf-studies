"""Blink-code ID decoding on rendered 100 FPS sequences, plus false IDs with no payload.

The LEDs run the Manchester code of markers.encode_id on their own clock (random phase,
+/-50 ppm), unsynchronised with the camera. The camera sways (angular random walk).

Decoder (the simple version described in REPORT.md):
  1. For every consecutive frame pair, look for the constellation in (new - old) [LEDs turned
     on] and in (old - new) [LEDs turned off], and check the LEDs are really dark in the 'off'
     frame (detect.detect_transition). A hit fixes the LED state on both frames.
  2. Between hits the state is held. Each frame then has a state 0/1 (or unknown).
  3. Runs of equal state are converted to slots: round(run_frames / SLOT_FRAMES).
  4. markers.decode_slots finds sync + 9 Manchester bits + parity.

usage: python -m experiments.blink [--seqs 3] [--procs 6]
"""
import argparse
import csv
import os
import time
from multiprocessing import Pool

import numpy as np

from experiments import sweep
from mc import camera, detect, markers, radiometry, scene

N_FRAMES = 120  # 1.2 s: guarantees one complete 0.48 s code word after the first sync


def frame_states(frames, K):
    n = len(frames)
    st = [-1] * n
    for k in range(1, n):
        sign, _ = detect.detect_transition(frames[k], frames[k - 1], K)
        if sign == 1:
            st[k - 1], st[k] = 0, 1
        elif sign == -1:
            st[k - 1], st[k] = 1, 0
    # hold the last known state through frames with no transition
    for k in range(1, n):
        if st[k] == -1:
            st[k] = st[k - 1]
    return st


def states_to_slots(st):
    slots, k = [], 0
    while k < len(st):
        j = k
        while j < len(st) and st[j] == st[k]:
            j += 1
        if st[k] != -1:
            slots += [st[k]] * int(round((j - k) / markers.SLOT_FRAMES))
        else:
            slots += [-1]
        k = j
    return slots[1:-1]  # the first and last runs are cut by the window


def sequence(cfg):
    rng = np.random.default_rng(cfg["seed"])
    cam = camera.Camera()
    bg = sweep.background(cfg["ground"], rng)
    R, t = scene.random_pose(cam, cfg["h"], rng)
    gk = cfg["ground"] if cfg["ground"] != "real" else "grass"
    flux = 0.0
    if cfg["led"]:
        nm, filt, I = sweep.LEDS[cfg["led"]]
        flux = radiometry.led_contrast(I, nm, filt, gk, cfg["h"], cam.fx) / 0.4 * cam.ground_dn10
    else:
        filt = "none"
    t_exp = radiometry.exposure_s(gk, filt)
    slots = markers.encode_id(cfg["id"])
    slot_s = markers.SLOT_FRAMES * sweep.FRAME_DT * (1 + rng.normal(0, 50e-6))
    phase = rng.uniform(0, len(slots) * slot_s)
    w = np.zeros(3)
    rot = np.zeros(3)
    payload = sweep.LED_PAYLOAD if cfg["led"] else scene.Payload(np.zeros((4, 4), np.float32), lid_m=0.01)
    glint_static = np.zeros((cam.height, cam.width), np.float32)
    scene.add_glints(glint_static, cam, rng, cfg.get("glints", 0) // 2)
    frames = []
    for k in range(N_FRAMES):
        w = 0.9 * w + rng.normal(0, np.radians(sweep.VIB_DEG_S) * np.sqrt(1 - 0.81), 3)  # AR(1) rate
        rot += w * sweep.FRAME_DT
        Rc = scene.rot_xyz(*rot)
        on = markers.led_state(slots, k * sweep.FRAME_DT, slot_s, phase)
        b = scene.camera_rotation_warp(bg, cam, Rc)
        sig = scene.render_signal(cam, b, cfg["ground"], filt, payload, Rc @ R, Rc @ t, flux * on)
        if cfg.get("glints"):
            sig += scene.camera_rotation_warp(glint_static, cam, Rc)
            scene.add_glints(sig, cam, rng, cfg["glints"] - cfg["glints"] // 2)  # flickering
        bl = cam.fx * np.hypot(w[0], w[1]) * t_exp
        frames.append(camera.sensor(sig, cam, rng, bl, rng.uniform(0, np.pi), 80))
    t0 = time.perf_counter()
    st = frame_states(frames, cam.K)
    ids = markers.decode_slots(states_to_slots(st))
    return dict(cfg, n_ids=len(ids), correct=sum(i == cfg["id"] for i in ids),
                wrong=sum(i != cfg["id"] for i in ids), known_frac=float(np.mean(np.array(st) >= 0)),
                decode_ms_per_frame=(time.perf_counter() - t0) * 1e3 / N_FRAMES)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seqs", type=int, default=3)
    ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    J, seed = [], 50_000_000
    for led in ("red630_nofilt_200mW", "ir940_bp940_200mW", "ir940_bp940_5mW", "red630_nofilt_5mW"):
        for h in (3.0, 6.0, 9.144, 12.0):
            for g in sweep.GROUNDS:
                for _ in range(a.seqs):
                    seed += 1
                    J.append(dict(led=led, h=h, ground=g, id=int(seed % 256), seed=seed, glints=10))
    for g in sweep.GROUNDS:  # no payload: any decoded ID is a false ID
        for _ in range(4 * a.seqs):
            seed += 1
            J.append(dict(led="", h=9.144, ground=g, id=-1, seed=seed, glints=30))
    with Pool(a.procs, initializer=sweep.init_worker) as p:
        rows = p.map(sequence, J, chunksize=1)
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(sweep.OUT, "blink.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, keys)
        wr.writeheader()
        wr.writerows(rows)
    print("blink:", len(rows), "sequences")


if __name__ == "__main__":
    main()
