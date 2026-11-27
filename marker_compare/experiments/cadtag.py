"""AprilTag built into the payload's CAD (REPORT section 12.2). Single frames, no LEDs.

Payload: a cylinder (mc/cylinder.py), diameter D (default 30 cm), length L = 45 cm, body rho 0.35.

Placements:
  'top'          - upright; tag36h11 inscribed in the end face facing the camera: outer size
                   (quiet zone included) = 0.95 D / sqrt(2), i.e. 13.4 / 20.2 / 26.9 cm for D = 20 / 30 / 40 cm;
  'side_lying'   - lying on its side at a random roll (any part of the curve may face up); a tag
                   of `tag` size wrapped round the curve, `wraps` copies spaced evenly;
  'side_upright' - upright, the same wrapped tags on the vertical wall (seen only obliquely).

Contrast:
  'printed' - laser toner on white (rho 0.05 / 0.85);
  'twotone' - moulded or printed two-colour plastic (rho 0.08 / 0.60, ASSUMED);
  'relief'  - one colour (rho 0.50), black cells recessed by `depth`. Seen from straight above,
              the vertical walls are invisible and recessed floors are as bright as raised tops,
              except where a wall shadows the floor: a strip d / tan(sun elevation) wide on the
              sun side of each recess. That shadow is the only contrast, so it depends on the sun.
Exposure: metered on the tag's light colour (70% of full scale), the setting Section 11.5 found
necessary.

ID schemes:
  1. a different tag36h11 ID per payload (587 IDs, hamming-0 decoding);
  2. the same tag on every payload plus an 8-bit ring code (7 bits + even parity) printed in the
     four circular segments between the tag and the rim of the end face, two cells per segment.
     It is read by projecting the cell centres through the tag's pose.

usage: python -m experiments.cadtag [--trials 20] [--procs 6]   -> results/cadtag.csv
"""
import argparse
import csv
import os
import time
from multiprocessing import Pool

import cv2
import numpy as np

from experiments import sweep
from mc import camera, cylinder as cy, detect, markers, radiometry, scene

FAM, TAG_ID = "tag36h11", 7
PPM = 2000                       # texture pixels per metre (0.5 mm)
CONTRAST = {"printed": (0.05, 0.85), "twotone": (0.08, 0.60), "relief": (0.50, 0.50)}
L_BODY, RHO_BODY = 0.45, 0.35
RING_ANGLES = np.radians([k * 90 + s for k in range(4) for s in (-18, 18)])
_cache = {}


def tag_bits(outer):
    """1 = light cell, 0 = dark cell, with the one-cell quiet zone, at PPM."""
    tex = markers.tag_texture(FAM, TAG_ID, outer, lid_m=outer + 0.02, px_per_m=PPM)
    ys, xs = np.nonzero(tex != np.float32(radiometry.RHO_PAYLOAD_BODY))   # crop to the tag + quiet zone
    tex = tex[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return tex > 0.5


def relief_shading(bits, depth, sun_p, rho):
    """Effective reflectance of a recessed-cell relief for a sun direction sun_p (payload frame,
    pointing to the sun, z toward the camera = -z). A recessed pixel is in shadow if any point
    within d / tan(elev) toward the sun is raised (a wall stands between it and the sun)."""
    elev = np.arcsin(np.clip(-sun_p[2], 1e-3, 1))
    L_sh = depth / np.tan(elev) * PPM                       # shadow length in texture pixels
    hx, hy = sun_p[0], sun_p[1]
    nrm = np.hypot(hx, hy) + 1e-12
    dx, dy = hx / nrm * L_sh, hy / nrm * L_sh
    raised = bits.astype(np.uint8)
    toward = np.zeros_like(raised)
    for f in np.linspace(0, 1, int(np.ceil(L_sh / 2)) + 2)[1:]:   # every ~2 texture px toward the sun
        M = np.float32([[1, 0, -dx * f], [0, 1, -dy * f]])
        toward |= cv2.warpAffine(raised, M, (bits.shape[1], bits.shape[0]), flags=cv2.INTER_NEAREST,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=1)
    shadow = (~bits) & (toward > 0)
    cos_i = np.sin(elev)
    out = np.full(bits.shape, rho, np.float32)
    out[shadow] = rho * cy.K_SKY / (cos_i + cy.K_SKY)
    return out


def ring_bits(code7):
    b = [(code7 >> (6 - i)) & 1 for i in range(7)]
    return b + [sum(b) & 1]


def build(cfg, R):
    """Cylinder model for this trial (the relief texture depends on the sun direction)."""
    D, r = cfg["D"], cfg["D"] / 2
    dark, light = CONTRAST[cfg["contrast"]]
    sun_p = R.T @ cy.sun_vector(cfg["sun_elev"], cfg["sun_az"])
    if cfg["place"] == "top":
        outer = 0.95 * D / np.sqrt(2)
        bits = tag_bits(outer)
        tag = relief_shading(bits, cfg["depth"], sun_p, light) if cfg["contrast"] == "relief" \
            else np.where(bits, light, dark).astype(np.float32)
        N = int(round(D * PPM))
        top = np.full((N, N), RHO_BODY, np.float32)
        o = (N - tag.shape[0]) // 2
        top[o:o + tag.shape[0], o:o + tag.shape[0]] = tag
        if cfg.get("ring") is not None:                       # ID scheme 2
            rc = (outer / 2 + r) / 2
            cell = int(0.024 * PPM / 2)
            for bit, a in zip(ring_bits(cfg["ring"]), RING_ANGLES):
                u, v = int((r + rc * np.cos(a)) * PPM), int((r + rc * np.sin(a)) * PPM)
                top[v - cell:v + cell, u - cell:u + cell] = light if bit else dark
        gx = (np.arange(N) + 0.5) / PPM - r
        top[np.hypot(*np.meshgrid(gx, gx)) > r] = RHO_BODY
        return cy.Cylinder(r, L_BODY, RHO_BODY, top=top, px_per_m=PPM), outer
    # wrapped round the side: tag u along the axis (z), tag v along the arc (theta)
    outer = cfg["tag"]
    bits = tag_bits(outer)
    tag = np.where(bits, light, dark).astype(np.float32)
    nz, nt = int(L_BODY * PPM), int(2 * np.pi * r * PPM)
    side = np.full((nz, nt), RHO_BODY, np.float32)
    s = tag.shape[0]
    for k in range(cfg["wraps"]):
        c0 = int((0.5 + k / cfg["wraps"]) * nt) % nt - s // 2      # theta = k * 360 / wraps
        cols = (np.arange(s) + c0) % nt
        side[nz // 2 - s // 2:nz // 2 - s // 2 + s][:, cols] = tag.T
    return cy.Cylinder(r, L_BODY, RHO_BODY, side=side), outer


def true_corners(cfg, R, t, outer, k_wrap=0):
    """3-D corners of the black square, in the order of markers.tag_object_corners."""
    e = markers.tag_geometry(FAM, outer)[0] / 2
    uv = np.array([[-e, -e], [e, -e], [e, e], [-e, e]])
    if cfg["place"] == "top":
        P = np.column_stack([uv, np.full(4, -L_BODY / 2)])
    else:
        r = cfg["D"] / 2
        th = uv[:, 1] / r + 2 * np.pi * k_wrap / cfg["wraps"]
        P = np.column_stack([r * np.cos(th), r * np.sin(th), uv[:, 0]])
    return P @ R.T + t


def trial(cfg):
    rng = np.random.default_rng(cfg["seed"])
    light = CONTRAST[cfg["contrast"]][1]
    fs = 0.70 * radiometry.effective_reflectance(cfg["ground"]) / light
    cam = camera.Camera(ground_level_fs=min(fs, 0.30))
    bg = sweep.background(cfg["ground"], rng)
    img = bg * cam.ground_dn10
    h = cfg["h"]
    yaw = rng.uniform(-np.pi, np.pi)
    lim = 0.4 * np.array([cam.width, cam.height]) / 2 / cam.fx
    off = rng.uniform(-1, 1, 2) * lim
    if cfg["place"] == "side_lying":
        roll = rng.uniform(-np.pi, np.pi)
        R, t = cy.lying_pose(yaw, roll, h, cfg["D"] / 2)
        t[:2] = off * t[2]
    else:
        R, t = cy.upright_pose(yaw, h, L_BODY, tilt_deg=rng.uniform(0, 10), rng=rng)
        t[:2] = off * t[2]
        roll = 0.0
    model, outer = build(cfg, R)
    model.render(img, cam, R, t, cy.sun_vector(cfg["sun_elev"], cfg["sun_az"]),
                 radiometry.effective_reflectance(cfg["ground"]))
    scene.add_glints(img, cam, rng, 10)
    frame = camera.sensor(img, cam, rng, 0.3, rng.uniform(0, np.pi), 80)
    dets = [d for d in sweep.tag_detector(FAM, "pupil")(frame) if detect.accept_tag(d)]
    good = [d for d in dets if d[0] == TAG_ID]
    row = dict(cfg, roll_deg=float(np.degrees(roll)), detected=bool(good), wrong_ids=len(dets) - len(good),
               view_deg=float(np.degrees(np.arctan(np.hypot(*off)))))
    if not good:
        return row
    c = good[0][1]
    # which wrapped copy was seen: the one whose true corners project closest
    best, Ptrue = np.inf, None
    for k in range(cfg.get("wraps", 1) if cfg["place"] != "top" else 1):
        P = true_corners(cfg, R, t, outer, k)
        uvp = P[:, :2] / P[:, 2:] * cam.fx + cam.K[:2, 2]
        err = np.abs(uvp - c).mean()
        if err < best:
            best, Ptrue, uv_true = err, P, uvp
    centre_px = c.mean(0)
    Xc = Ptrue.mean(0)
    ray = np.array([(centre_px[0] - cam.K[0, 2]) / cam.fx, (centre_px[1] - cam.K[1, 2]) / cam.fx, 1.0]) * Xc[2]
    obj = markers.tag_object_corners(FAM, outer)
    yaw_est = detect.similarity_yaw(obj, c, cam.K)
    yaw_true = detect.similarity_yaw(obj, uv_true, cam.K)
    sol = detect.solve_ippe(obj, c, cam.K)
    wrap = lambda a: float(np.degrees((a + np.pi) % (2 * np.pi) - np.pi))
    row.update(lat_cm=float(np.hypot(*(ray[:2] - Xc[:2]))) * 100, yaw_err=wrap(yaw_est - yaw_true),
               corner_px_err=float(best))
    if sol is not None:
        row["yaw_pnp_err"] = wrap(detect.heading(sol[0]) - yaw_true)
    if cfg["place"] == "top":
        # yaw of the payload itself: tag heading vs the payload's yaw (both about the camera axis)
        row["yaw_payload_err"] = wrap(yaw_est - detect.heading(R))
    if cfg.get("ring") is not None and sol is not None:
        row.update(ring_decode(frame, cam, sol, outer, cfg))
    return row


def ring_decode(frame, cam, sol, outer, cfg):
    """Scheme 2: sample the 8 ring cells through the tag's pose; threshold midway; check parity."""
    Rt, tt, _ = sol
    r = cfg["D"] / 2
    rc = (outer / 2 + r) / 2
    pts = np.column_stack([rc * np.cos(RING_ANGLES), rc * np.sin(RING_ANGLES), np.zeros(8)]) @ Rt.T + tt
    uv = pts[:, :2] / pts[:, 2:] * cam.fx + cam.K[:2, 2]
    vals = []
    for u, v in uv:
        ui, vi = int(round(u)), int(round(v))
        if not (1 <= ui < cam.width - 1 and 1 <= vi < cam.height - 1):
            return dict(ring_ok=False, ring_wrong=False)
        vals.append(frame[vi - 1:vi + 2, ui - 1:ui + 2].mean())
    vals = np.array(vals)
    bits = (vals > (vals.max() + vals.min()) / 2).astype(int)
    if vals.max() - vals.min() < 15 or bits[:7].sum() & 1 != bits[7]:
        return dict(ring_ok=False, ring_wrong=False)
    code = int("".join(map(str, bits[:7])), 2)
    return dict(ring_ok=code == cfg["ring"], ring_wrong=code != cfg["ring"])


def jobs(n):
    J, seed = [], 97_000_000
    H = (1.0, 2.0, 3.0, 6.0, 9.144, 12.0)
    def add(m, **c):
        nonlocal seed
        for _ in range(m):
            seed += 1
            base = dict(D=0.30, contrast="printed", depth=0.0, sun_elev=50.0, tag=0.20, wraps=1, ring=None)
            base.update(c)
            if base.get("ring") == "rand":
                base["ring"] = int(1 + seed % 126)               # not all-0 / all-1
            J.append(dict(base, seed=seed, sun_az=float(seed % 360)))
    for g in ("grass", "concrete", "asphalt"):
        for D in (0.20, 0.30, 0.40):
            for con in ("printed", "twotone"):
                for h in H:
                    add(n, part="top", place="top", D=D, contrast=con, h=h, ground=g,
                        ring="rand" if D == 0.30 else None)
        for tag in (0.12, 0.20):
            for wraps in (1, 4):
                for h in H:
                    add(n, part="side_lying", place="side_lying", tag=tag, wraps=wraps, h=h, ground=g)
        for wraps in (1, 4):
            for h in (1.0, 3.0, 6.0, 9.144):
                add(n, part="side_upright", place="side_upright", wraps=wraps, h=h, ground=g)
    for elev in (10.0, 20.0, 30.0, 45.0, 60.0, 75.0):          # relief: shading only
        for depth in (0.002, 0.005, 0.010):
            for h in (3.0, 6.0):
                add(n, part="relief", place="top", contrast="relief", depth=depth, sun_elev=elev, h=h,
                    ground="concrete")
    return J


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    J = jobs(a.trials)
    t0 = time.time()
    with Pool(a.procs, initializer=sweep.init_worker) as p:
        rows = p.map(trial, J, chunksize=4)
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(sweep.OUT, "cadtag.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    print(f"cadtag: {len(J)} trials in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
