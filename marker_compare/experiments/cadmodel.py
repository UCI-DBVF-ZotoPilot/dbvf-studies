"""Markerless: yaw from fitting the known CAD model to the image (REPORT section 12.3).

Payload: a plain cylinder (D 30 cm, L 45 cm, rho 0.35), upright or lying on its side, with a few
asymmetric features of size s:
  upright: 'none' (fully symmetric), 'latch' (a box sticking out of the wall at the top rim),
           'two_latches' (two, 180 deg apart: a 2-fold symmetry), 'handle' (a dark box on the end
           face, off centre), 'notch' (a dark slot in the end face at the rim);
  lying:   'none' (the axis has a 180-deg ambiguity), 'end_handle' (a box on one end cap).
Truth: upright tilt 0-2 deg (standing on level ground; the fit assumes 0); lying roll 0.

Fit (no learning): the height is known (rangefinder) and so is the sun direction (time and
place). The lateral position starts from the truth plus 2 px of noise, standing in for any
detector. The model is rendered (mc/cylinder.py, same shading as the scene) for candidate poses
over a constant background, and compared with the image patch by normalised cross-correlation
(NCC: silhouette, edges and shading together). Steps: yaw every 3 deg over 360 deg; x, y on a
5 x 5 grid (0.75 px); yaw +/-3 deg at 0.25 deg. The patch is resampled so it is at most 80 px.

Scored: yaw error against the truth, modulo nothing. A gross error (> 20 deg) is a symmetry flip
or an ambiguity. The NCC curve's second-best peak (> 20 deg from the best) shows how close the
ambiguity came.

usage: python -m experiments.cadmodel [--trials 12] [--procs 6]   -> results/cadmodel.csv
"""
import argparse
import csv
import os
import time
from multiprocessing import Pool

import cv2
import numpy as np

from experiments import sweep
from mc import camera, cylinder as cy, radiometry, scene

D, L, RHO = 0.30, 0.45, 0.35
SUN = (50.0, 30.0)


def model(shape, feat, s):
    r = D / 2
    boxes, top = [], None
    if shape == "upright":
        if feat in ("latch", "two_latches"):
            for th in ((0.0,) if feat == "latch" else (0.0, np.pi)):
                c = np.array([(r + s / 4) * np.cos(th), (r + s / 4) * np.sin(th), -L / 2 + s / 2])
                boxes.append((c, (s / 4 + 0.002, s / 2, s / 2), RHO))
        elif feat == "handle":
            boxes.append(((r / 2, 0.0, -L / 2 - s / 4), (s / 2, s / 4, s / 4), 0.15))
        elif feat == "notch":
            N = int(D * 2000)
            top = np.full((N, N), RHO, np.float32)
            v0 = N // 2 - int(s / 2 * 2000)
            top[v0:v0 + int(s * 2000), N - int(s * 2000):] = 0.05
    elif feat == "end_handle":
        boxes.append(((0.0, 0.0, L / 2 + s / 2), (s / 2, s / 2, s / 2), RHO))
    return cy.Cylinder(r, L, RHO, top=top, px_per_m=2000, boxes=boxes)


def pose(shape, yaw, h, off, rng=None, tilt=0.0):
    if shape == "upright":
        R, t = cy.upright_pose(yaw, h, L, tilt_deg=tilt, rng=rng)
    else:
        R, t = cy.lying_pose(yaw, 0.0, h, D / 2)
    t[:2] = off
    return R, t


def roi_of(m, cam, R, t, margin=0.25):
    P = m.corners() @ R.T + t
    uv = P[:, :2] / P[:, 2:] * cam.fx + cam.K[:2, 2]
    lo, hi = uv.min(0), uv.max(0)
    pad = (hi - lo) * margin + 3
    return np.floor(lo - pad).astype(int), np.ceil(hi + pad).astype(int)


def trial(cfg):
    rng = np.random.default_rng(cfg["seed"])
    cam = camera.Camera()
    rho_g = radiometry.effective_reflectance(cfg["ground"])
    sun = cy.sun_vector(*SUN)
    m = model(cfg["shape"], cfg["feat"], cfg["s"])
    yaw = rng.uniform(-np.pi, np.pi)
    zc = cfg["h"] - (L / 2 if cfg["shape"] == "upright" else D / 2)
    off = rng.uniform(-1, 1, 2) * 0.3 * np.array([cam.width, cam.height]) / 2 / cam.fx * zc
    R, t = pose(cfg["shape"], yaw, cfg["h"], off, rng, rng.uniform(0, 2))
    img = sweep.background(cfg["ground"], rng) * cam.ground_dn10
    m.render(img, cam, R, t, sun, rho_g)
    frame = camera.sensor(img, cam, rng, 0.3, rng.uniform(0, np.pi), 80).astype(np.float32)

    # patch around the payload, resampled to <= 80 px; rays for 2x2 samples per patch pixel
    (x0, y0), (x1, y1) = roi_of(m, cam, R, t)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, cam.width), min(y1, cam.height)
    f = int(np.ceil(max(x1 - x0, y1 - y0) / 80))
    w, hh = (x1 - x0) // f, (y1 - y0) // f
    x1, y1 = x0 + w * f, y0 + hh * f
    obs = cv2.resize(frame[y0:y1, x0:x1], (w, hh), interpolation=cv2.INTER_AREA)
    bgv = float(np.median(np.concatenate([obs[0], obs[-1], obs[:, 0], obs[:, -1]])))
    g = (np.array([0.25, 0.75]) - 0.5) * f
    yy, xx = np.mgrid[0:hh, 0:w]
    U = (x0 + (xx + 0.5) * f - 0.5)[..., None, None] + g[None, None, None, :] + 0 * g[None, None, :, None]
    V = (y0 + (yy + 0.5) * f - 0.5)[..., None, None] + g[None, None, :, None] + 0 * g[None, None, None, :]
    d = np.column_stack([((U - cam.K[0, 2]) / cam.fx).ravel(), ((V - cam.K[1, 2]) / cam.fx).ravel(),
                         np.ones(U.size)])
    o = obs - obs.mean()
    on = np.sqrt((o * o).sum()) + 1e-9

    def ncc(yw, dxy):
        Rc, tc = pose(cfg["shape"], yw, cfg["h"], off0 + dxy)
        hit, val = m.trace(d, Rc, tc, sun, rho_g)
        ren = np.where(hit, val * cam.ground_dn10 / 4, bgv).reshape(hh, w, 4).mean(-1)
        rr = ren - ren.mean()
        return float((o * rr).sum() / (on * (np.sqrt((rr * rr).sum()) + 1e-9)))

    px = zc / cam.fx                                   # metres per pixel at the payload's centre
    off0 = off + rng.normal(0, 2, 2) * px              # stand-in for any detector's 2 px error
    yaws = np.radians(np.arange(-180, 180, 3.0))
    curve = np.array([ncc(y, np.zeros(2)) for y in yaws])
    ib = int(np.argmax(curve))
    best_y = yaws[ib]
    grid = np.arange(-2, 3) * 0.75 * px
    dxy = max(((ncc(best_y, np.array([a, b])), (a, b)) for a in grid for b in grid))[1]
    fine = best_y + np.radians(np.arange(-3, 3.01, 0.25))
    fv = [ncc(y, np.array(dxy)) for y in fine]
    est = fine[int(np.argmax(fv))]
    period = 2 * np.pi
    err = np.degrees((est - yaw + np.pi) % period - np.pi)
    far = np.abs(np.degrees((yaws - best_y + np.pi) % (2 * np.pi) - np.pi)) > 20
    second = float(curve[far].max())
    return dict(cfg, yaw_err=float(err), gross=bool(abs(err) > 20), ncc_best=float(curve[ib]),
                ncc_second=second, ncc_gap=float(curve[ib] - second),
                feat_px=float(cfg["s"] * cam.fx / zc), patch_px=int(max(w, hh)), resample=f)


def jobs(n):
    J, seed = [], 98_000_000
    confs = [("upright", "none", 0.04)] + [("upright", "latch", s) for s in (0.02, 0.04, 0.06)] + \
            [("upright", "two_latches", 0.04), ("upright", "handle", 0.04), ("upright", "notch", 0.04),
             ("lying", "none", 0.04)] + [("lying", "end_handle", s) for s in (0.02, 0.04, 0.06)]
    for shape, feat, s in confs:
        for h in (1.0, 3.0, 6.0, 9.144, 12.0):
            for _ in range(n):
                seed += 1
                J.append(dict(shape=shape, feat=feat, s=s, h=h, ground="grass" if seed % 2 else "concrete",
                              seed=seed))
    return J


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=12)
    ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    J = jobs(a.trials)
    t0 = time.time()
    with Pool(a.procs, initializer=sweep.init_worker) as p:
        rows = p.map(trial, J, chunksize=2)
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(sweep.OUT, "cadmodel.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    print(f"cadmodel: {len(J)} trials in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
