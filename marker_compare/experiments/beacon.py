"""Image-level test of the compact 50 x 50 mm PCB beacon (REPORT section 13).

Each job renders a short sequence (100 FPS) of the beacon (mc/beacon.py) on a daylight ground:
the shared blink code, camera sway, mixed glints, MJPEG Q80, the lens's defocus at that distance,
and the drone's exposure control (it lowers exposure as it descends so the LED peaks stay at or
below ~200 DN; above that range, auto-exposure keeps the ground at 30% of full scale).

The estimator is descent_study.py's staged one, fed by the code-gated detector of Section 11
(K = 3, 'dark' rule, gyro-aided registration). Only 'turned on' events are used, so every
measurement is taken in the frame where the LEDs are lit.
  - far stage: the gated tracks within one board radius of the brightest one form the cluster;
    its centroid is the flux-weighted centroid of the registered ON-OFF difference over that
    region (the LEDs are 2-5.5 px apart at 9 m and partly merged). Then bearing x rangefinder
    height, with the IMU attitude, exactly as descent_study.py;
  - near stage (<= 3 m, once 5 gated dots are separate): the 5 brightest, every one of the 120
    assignments solved with SQPnP against the nominal 3-D layout, lowest reprojection error wins;
    then gravity-aided PnP (IMU tilt + PnP heading) for the world frame, and unaided PnP for the
    beacon frame and yaw.
The error model (attitude, rangefinder, slope, calibration, board) is descent_study's nominal one,
drawn once per sequence. Vision-only errors are reported too.

modes: descent | power | glints.   usage: python -m experiments.beacon descent [--seqs 12] [--procs 6]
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
from mc import beacon as bc, camera, gating, radiometry, scene

PERMS = list(itertools.permutations(range(5)))
GROUNDS3 = ("grass", "concrete", "asphalt")
HEIGHTS = (9.144, 7.0, 5.0, 4.0, 3.0, 2.5, 2.0, 1.5, 1.0, 0.7, 0.5, 0.3, 0.2, 0.15)
ZERO = {k: 0.0 for k in bc.NOMINAL}


def render(cfg, rng, S):
    """-> frames, states, per-frame truth, sequence info."""
    radiometry.set_visible_qe(cfg.get("qe", 0.55))
    h, filt, ground = cfg["h"], cfg["filt"], cfg["ground"]
    if cfg["mode"] == "power":                          # beacon 60 px from the image edge, camera level
        yaw = rng.uniform(0, 2 * np.pi)
        R_cw0 = bc.rot(np.pi, 0, yaw).T
        off = R_cw0.T[:2, 0] * h * cfg.get("edge_px", 580) / bc.FX   # 580 px = 60 px from the image edge
        geo = bc.pose_geometry(rng, h, S, off=off, tilt=False, slope=False, yaw=yaw)
    else:
        geo = bc.pose_geometry(rng, h, S)
    P = bc.built_board(rng, S) if S["xy_mm"] > 0 else bc.P_NOM.copy()
    dist = float(np.linalg.norm(geo["t_cb"]))
    sig_opt = bc.defocus_sigma_px(dist)
    I0 = cfg["mA"] * bc.MW_SR_PER_MA / 1000.0           # W/sr on axis, per LED

    def fluxes(cam, R_cb, t_cb):
        Pc = P @ R_cb.T + t_cb
        d = np.linalg.norm(Pc, axis=1)
        n_c = R_cb @ np.array([0, 0, 1.0])
        cos_t = np.clip(-(Pc @ n_c) / d, 0, None)     # Lambertian LEDs facing up
        C = np.array([radiometry.led_contrast(I0 * c, 660, filt, ground, di, bc.FX) for c, di in zip(cos_t, d)])
        uv = Pc[:, :2] / Pc[:, 2:] * bc.FX + cam.K[:2, 2]
        return uv, C / 0.4 * cam.ground_dn10, d
    # exposure control: lower exposure until the brightest LED pixel is <= ~200 DN (8 bit)
    cam = camera.Camera(psf_sigma_px=sig_opt)
    uv0, f0, d0 = fluxes(cam, geo["R_cb"], geo["t_cb"])
    s_eff = np.hypot(sig_opt, bc.LED_SIGMA_M * bc.FX / d0.min())
    e = min(1.0, 800.0 / (cam.ground_dn10 + f0.max() * bc.peak_fraction(s_eff)))
    cam = camera.Camera(psf_sigma_px=sig_opt, ground_level_fs=0.30 * e)
    t_exp = radiometry.exposure_s(ground, filt) * e
    gain = radiometry.effective_reflectance(ground, "none") / radiometry.effective_reflectance(ground, filt)
    gl = scene.GlintField(cam, np.random.default_rng(cfg["seed"] + 7), cfg["glints"], gain,
                          mix=(0, 1, 0) if cfg.get("sparkle") else (1, 1, 1))
    if cfg.get("near_glints"):                           # flickering glints right next to the board
        r_px = 0.035 * bc.FX / dist + 4
        a = rng.uniform(0, 2 * np.pi, cfg["near_glints"])
        rr = r_px + rng.uniform(1, 8, cfg["near_glints"])
        xy = uv0.mean(0) + np.column_stack([rr * np.cos(a), rr * np.sin(a)])
        n = len(xy)
        gl.kind = np.concatenate([gl.kind, np.ones(n, int)]); gl.xy = np.vstack([gl.xy, xy])
        gl.r = np.concatenate([gl.r, rng.uniform(0.4, 1.5, n)])
        gl.amp = np.concatenate([gl.amp, rng.uniform(2, 20, n) * gain * cam.ground_dn10])
        gl.q = np.concatenate([gl.q, rng.uniform(0.2, 0.8, n)]); gl.on = np.concatenate([gl.on, rng.random(n) < 0.5])
        gl.v = np.vstack([gl.v, np.zeros((n, 2))]); gl.sync = np.concatenate([gl.sync, np.zeros(n, bool)])
    bg = sweep.background(ground, rng)
    slots = bc_code(cfg["id"])
    slot_s = 2 * sweep.FRAME_DT * (1 + rng.normal(0, 50e-6))
    phase = rng.uniform(0, len(slots) * slot_s)
    w, rotv = np.zeros(3), np.zeros(3)
    frames, states, truth = [], [], []
    for k in range(cfg["frames"]):
        w = 0.9 * w + rng.normal(0, np.radians(sweep.VIB_DEG_S) * np.sqrt(1 - 0.81), 3)
        rotv += w * sweep.FRAME_DT
        Rs = scene.rot_xyz(*rotv)
        R_cb, t_cb = Rs @ geo["R_cb"], Rs @ geo["t_cb"]
        on = from_code(slots, k * sweep.FRAME_DT, slot_s, phase)
        sig = scene.render_signal(cam, scene.camera_rotation_warp(bg, cam, Rs @ geo["R_rel"]), ground, filt,
                                  bc.board_payload(), R_cb, t_cb)
        uv, fl, d = fluxes(cam, R_cb, t_cb)
        if on:
            for (u, v), f, di in zip(uv, fl, d):
                bc.add_spot(sig, u, v, f, bc.LED_SIGMA_M * bc.FX / di)
        gl.render(sig, cam, Rs)
        gl.step()
        bl = bc.FX * np.hypot(w[0], w[1]) * t_exp
        frames.append(camera.sensor(sig, cam, rng, bl, rng.uniform(0, np.pi), 80))
        states.append(on)
        truth.append(dict(Rs=Rs, R_cb=R_cb, t_cb=t_cb, R_cw=Rs @ geo["R_cw"], uv=uv, flux=fl))
    return frames, states, truth, dict(geo=geo, P=P, cam=cam, e=e, sig_opt=sig_opt, dist=dist)


def bc_code(tag_id):
    from mc import markers
    return markers.encode_id(tag_id)


def from_code(slots, t, slot_s, phase):
    from mc import markers
    return markers.led_state(slots, t, slot_s, phase)


def solve_unlabelled(meas, Kest):
    best = None
    for perm in PERMS:
        img = meas[list(perm)]
        ok, rv, tv = cv2.solvePnP(bc.P_NOM, img.reshape(-1, 1, 2), Kest, None, flags=cv2.SOLVEPNP_SQPNP)
        if not ok:
            continue
        pr, _ = cv2.projectPoints(bc.P_NOM, rv, tv, Kest, None)
        rms = float(np.sqrt(np.mean(np.sum((pr.reshape(-1, 2) - img) ** 2, 1))))
        if best is None or rms < best[3]:
            best = (rv, tv, perm, rms)
    return best


def job(cfg):
    rng = np.random.default_rng(cfg["seed"])
    S = bc.NOMINAL if cfg["errors"] else ZERO
    frames, states, truth, info = render(cfg, rng, S)
    geo, cam = info["geo"], info["cam"]
    h = cfg["h"]
    # per-sequence error draws (descent_study.py)
    Kest = cam.K.copy()
    Kest[0, 0] = Kest[1, 1] = bc.FX * (1 + rng.normal(scale=S["fx_rel"]))
    Kest[0, 2] += rng.normal(scale=S["pp_px"]); Kest[1, 2] += rng.normal(scale=S["pp_px"])
    Ratt = bc.small_rot(rng, S["att_deg"])
    n_g = geo["slope"] @ np.array([0, 0, 1.0])
    C_w = geo["C_w"]
    C_b = geo["slope"].T @ C_w
    g_rng = np.random.default_rng(cfg["seed"] + 3)
    Kinv = np.linalg.inv(cam.K)
    r_c_px = 0.035 * bc.FX / info["dist"] + 4          # board half-diagonal + margin (ROI radius)
    r_grp = 0.075 * bc.FX / info["dist"] + 4           # a full diagonal: farthest dot from the brightest
    max_area = int(3 * np.pi * (3 * info["sig_opt"] + bc.LED_SIGMA_M * bc.FX / info["dist"] * 3) ** 2 + 400)
    # while the dots are unresolved (closest pair < 10 px apart, above ~2.7 m) the cluster is one
    # source: associate and suppress within the cluster's radius; below that, 4 px per dot
    sep_px = 0.030 * bc.FX / info["dist"]
    clustered = sep_px < 10
    g = gating.Gater(max_area=max_area, assoc_px=(r_c_px if clustered else gating.ASSOC_PX),
                     ignore_weak=0.3 if clustered else 0.0)
    def in_view(k):                                    # the whole cluster inside the image (12 px margin)
        uv = truth[k]["uv"]
        return bool((uv[:, 0] > 12).all() and (uv[:, 0] < cam.width - 12).all() and (uv[:, 1] > 12).all()
                    and (uv[:, 1] < cam.height - 12).all())
    trans_on = [k for k in range(1, len(frames)) if states[k] == 1 and states[k - 1] == 0 and in_view(k)]
    far, near, vis_px, peaks = [], [], [], []
    for k, f in enumerate(frames):
        H = None if k == 0 else cam.K @ bc.small_rot(g_rng, 0.02) @ truth[k]["Rs"] @ truth[k - 1]["Rs"].T @ Kinv
        hit = g.push(f, H)
        if states[k]:
            uvt = truth[k]["uv"]
            ok = [(u, v) for u, v in uvt if 2 <= u < cam.width - 2 and 2 <= v < cam.height - 2]
            if ok:
                peaks.append(max(int(f[int(round(v)), int(round(u))]) for u, v in ok))
        gated = [t for t in hit if t.chain >= 3 and t.events[-1][1] == 1]
        if not gated or k not in trans_on:
            continue
        # the beacon is several tracks switching together; a glint that slipped through is one:
        # take the group (within one board diagonal) with the most members, then the most flux
        groups = [[t for t in gated if np.hypot(*(t.xy - s.xy)) <= r_grp] for s in gated]
        mem = max(groups, key=lambda m: (len(m), sum(t.flux for t in m)))
        cx, cy = np.mean([t.xy for t in mem], axis=0)
        d, thr = g.last["d"], g.last["thr"]
        x0, x1 = int(max(cx - r_c_px, 0)), int(min(cx + r_c_px + 1, cam.width))
        y0, y1 = int(max(cy - r_c_px, 0)), int(min(cy + r_c_px + 1, cam.height))
        roi = np.clip(d[y0:y1, x0:x1].astype(np.float64), 0, None)
        roi[roi < 0.5 * thr] = 0
        if roi.sum() <= 0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        uv_far = np.array([(roi * xx).sum() / roi.sum(), (roi * yy).sum() / roi.sum()])
        T = truth[k]
        uv_true = (T["uv"] * T["flux"][:, None]).sum(0) / T["flux"].sum()
        err_px = float(np.hypot(*(uv_far - uv_true)))
        if err_px > r_c_px:                           # not the beacon (a glint cluster)
            far.append(dict(wrong=True, k=k))
            continue
        # far stage (descent_study.py)
        R_cw = T["R_cw"]
        R_est = Ratt @ R_cw
        ray_c = np.linalg.inv(Kest) @ np.array([uv_far[0], uv_far[1], 1.0])
        ray_w = R_est.T @ ray_c
        d_true = R_cw.T @ np.array([0, 0, 1.0])
        r_true = -(n_g @ C_w) / (n_g @ d_true)
        r_meas = r_true * (1 + rng.normal(scale=S["rf_rel"])) + rng.normal(scale=S["rf_abs"])
        h_rf = r_meas * -(R_est.T @ np.array([0, 0, 1.0]))[2]
        est_C = -(h_rf / -ray_w[2]) * ray_w
        vis_px.append(err_px * info["dist"] / bc.FX * 100)          # vision-only, cm at the beacon
        far.append(dict(wrong=False, k=k, lat=float(np.hypot(*(est_C[:2] - C_w[:2])))))
        # near stage
        if h <= 3.0 and len(mem) >= 5:
            top = sorted(mem, key=lambda t: -t.flux)[:5]
            meas = np.array([t.meas for t in top])
            best = solve_unlabelled(meas, Kest)
            if best is None or best[3] > 2.0 + 0.5 * info["sig_opt"]:
                near.append(dict(ok=False))
                continue
            rv, tv, perm, rms = best
            true_led = [int(np.argmin(np.hypot(*(T["uv"] - m).T))) for m in meas]
            misid = any(true_led[perm[i]] != i for i in range(5))
            Re0 = cv2.Rodrigues(rv)[0]
            R_imu = Ratt @ R_cw
            M = R_imu.T @ Re0
            psi = np.arctan2(M[1, 0] - M[0, 1], M[0, 0] + M[1, 1])
            Rz = bc.rot(0, 0, psi)
            Rg = R_imu @ Rz
            A, bb = [], []
            for Pi, (u, v) in zip(bc.P_NOM, meas[list(perm)]):
                x = np.linalg.inv(Kest) @ np.array([u, v, 1.0])
                X = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
                A.append(X); bb.append(-X @ Rg @ Pi)
            tg = np.linalg.lstsq(np.vstack(A), np.concatenate(bb), rcond=None)[0]
            Cg = Rz @ (-Rg.T @ tg)
            R_cb_true = T["R_cb"]
            Ce = (-Re0.T @ tv).ravel()
            xt, xe = R_cb_true.T[:, 0], Re0.T[:, 0]
            yaw = abs(np.degrees(np.arctan2(xt[0] * xe[1] - xt[1] * xe[0], xt[0] * xe[0] + xt[1] * xe[1])))
            # truth for the beacon frame: the camera centre in beacon coordinates at frame k
            C_b_k = -R_cb_true.T @ T["t_cb"]
            near.append(dict(ok=True, misid=misid, g_lat=float(np.hypot(*(Cg[:2] - C_w[:2]))),
                             lat_b=float(np.hypot(*(Ce[:2] - C_b_k[:2]))), yaw=float(yaw)))
    good_far = [x for x in far if not x["wrong"]]
    # detection after lock: share of in-view ON transitions after the first good far estimate
    after = [k for k in trans_on if good_far and k >= good_far[0]["k"]]
    hitk = {x["k"] for x in good_far}
    row = dict(cfg, n_on=len(trans_on), n_far=len(good_far), far_wrong=sum(x["wrong"] for x in far),
               far_rate=(sum(k in hitk for k in after) / len(after)) if after else 0.0,
               exposure=info["e"], sigma_px=info["sig_opt"], dist=info["dist"],
               peak_dn=float(np.max(peaks)) if peaks else np.nan, sat=bool(peaks and np.max(peaks) >= 250))
    if good_far:
        row.update(far_lat_cm=float(np.median([x["lat"] for x in good_far])) * 100,
                   far_vis_cm=float(np.median(vis_px)))
    nk = [x for x in near if x["ok"]]
    row.update(n_near_try=len(near), n_near=len(nk))
    if nk:
        row.update(g_lat_cm=float(np.median([x["g_lat"] for x in nk])) * 100,
                   lat_b_cm=float(np.median([x["lat_b"] for x in nk])) * 100,
                   yaw_deg=float(np.median([x["yaw"] for x in nk])),
                   misid_rate=float(np.mean([x["misid"] for x in nk])))
    return row


def jobs(mode, n, glint_ma=80.0):
    J, seed = [], {"descent": 99_000_000, "power": 99_500_000, "glints": 99_800_000}[mode]
    def add(**c):
        nonlocal seed
        for gnd in GROUNDS3:
            for _ in range(n):
                seed += 1
                J.append(dict(dict(mode=mode, glints=30, qe=0.55, errors=True, frames=40), **c, ground=gnd,
                              seed=seed, id=int(seed % 256)))
    if mode == "descent":
        for filt, mA in (("none", 20.0), ("bp660_30", 20.0), ("none", glint_ma)):
            for h in HEIGHTS:
                add(h=h, filt=filt, mA=mA)
    elif mode == "power":
        for qe in (0.3, 0.55, 0.7):
            for mA in (10.0, 20.0, 40.0, 80.0, 160.0, 320.0, 640.0):
                add(h=9.144, filt="none", mA=mA, qe=qe, errors=False, frames=80)
            for mA in (1.0, 2.0, 5.0, 10.0, 20.0, 40.0, 80.0):
                add(h=9.144, filt="bp660_30", mA=mA, qe=qe, errors=False, frames=80)
    else:
        for filt, mA in (("none", glint_ma), ("bp660_30", 20.0)):
            for h in (9.144, 3.0):
                for gcfg in (dict(glints=30), dict(glints=100), dict(glints=300), dict(glints=100, sparkle=True),
                             dict(glints=30, near_glints=10)):
                    add(h=h, filt=filt, mA=mA, frames=80, **gcfg)
    return J


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["descent", "power", "glints"])
    ap.add_argument("--seqs", type=int, default=12)
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--glint-ma", type=float, default=80.0)
    a = ap.parse_args()
    J = jobs(a.mode, a.seqs, a.glint_ma)
    t0 = time.time()
    with Pool(a.procs, initializer=sweep.init_worker) as p:
        rows = p.map(job, J, chunksize=1)
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(sweep.OUT, f"beacon_{a.mode}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    print(f"beacon {a.mode}: {len(J)} sequences in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
