"""All Monte-Carlo experiments. One trial = render frame(s) -> detect -> compare with truth.

usage: python -m experiments.sweep [main|stress|size|avg|false|blink|all] [--trials N]
Writes results/<experiment>.csv (small). Background plates must exist (extract_backgrounds.py).
"""
import argparse
import os
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np

from mc import camera, detect, markers, radiometry, scene

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
HEIGHTS = [3.0, 4.5, 6.0, 7.5, 9.144, 10.5, 12.0]
GROUNDS = ["grass", "concrete", "asphalt", "real"]
FRAME_DT = 0.01        # 100 FPS
VIB_DEG_S = 10.0       # ASSUMED 1-sigma camera angular rate per axis (hover + vibration, soft mount)
TAG_ID = 7

# LED variants: name -> (wavelength nm, filter, radiant intensity W/sr)
LEDS = {
    "red630_nofilt_200mW": (630, "none", 0.2),
    "red630_nofilt_5mW": (630, "none", 0.005),
    "red660_bp660_200mW": (660, "bp660", 0.2),
    "ir940_bp940_200mW": (940, "bp940", 0.2),
    "ir940_bp940_5mW": (940, "bp940", 0.005),
}

_bg_cache, _det_cache, _tex_cache = {}, {}, {}


def background(kind, rng):
    """Re-use a few full-frame backgrounds per kind (generation is the slow part), with random flips."""
    lst = _bg_cache.setdefault(kind, [])
    if len(lst) < 6:
        lst.append(scene.make_background(kind, (800, 1280), rng))
    b = lst[rng.integers(len(lst))]
    return np.ascontiguousarray(b[:: rng.choice([-1, 1]), :: rng.choice([-1, 1])])


def tag_payload(fam, outer):
    k = (fam, outer)
    if k not in _tex_cache:
        lid = max(0.40, outer + 0.06)  # tags larger than the 30 cm area get a bigger lid
        _tex_cache[k] = scene.Payload(markers.tag_texture(fam, TAG_ID, outer, lid), lid_m=lid)
    return _tex_cache[k]


def tag_detector(fam, backend, dec=1.0):
    k = (fam, backend, dec)
    if k not in _det_cache:
        _det_cache[k] = detect.TagDetector(fam, backend, dec)
    return _det_cache[k]


# LEDs sit on a matte-black lid: a grey lid saturates under a 660 nm filter over grass (rho 0.05)
LED_PAYLOAD = scene.Payload(np.full((400, 400), radiometry.RHO_BLACK_TONER, np.float32), leds=markers.LED_LAYOUT)


def small_rotation(rng, sigma_rad):
    return scene.rot_xyz(*rng.normal(0, sigma_rad, 3))


def blur_for(cam, rng, t_exp, extra):
    w = np.radians(rng.normal(0, VIB_DEG_S, 2))
    return cam.fx * np.hypot(*w) * t_exp + extra, rng.uniform(0, np.pi)


def add_tag_glint(sig, cam, R, t, edge, rng):
    """Specular highlight of the sun on a glossy/laminated tag: a saturating soft blob over part
    of the tag."""
    c = cam.K @ (R @ np.array([rng.uniform(-.3, .3) * edge, rng.uniform(-.3, .3) * edge, 0]) + t)
    u, v = c[:2] / c[2]
    r = 0.2 * edge * cam.fx / t[2]
    yy, xx = np.mgrid[0:cam.height, 0:cam.width]
    sig += 3 * cam.full_well_dn10 * np.exp(-((xx - u) ** 2 + (yy - v) ** 2) / (2 * r * r))


def result_row(cfg, sol, R, t, extra=None, yaw_sim=None):
    row = dict(cfg)
    row.update(detected=sol is not None)
    if sol is not None:
        Re, te = sol
        if yaw_sim is not None:  # yaw from the 2-D similarity fit (see detect.similarity_yaw)
            row["yaw_sim"] = float(np.degrees((yaw_sim - detect.heading(R) + np.pi) % (2 * np.pi) - np.pi))
        lat, dz, yaw = detect.pose_errors(Re, te, R, t)
        ray = te / te[2] * t[2]                       # bearing to the marker centre x known height
        row.update(lat=lat, dz=dz, yaw=yaw, lat_ray=float(np.hypot(*(ray[:2] - t[:2]))),
                   ex=te[0] - t[0], ey=te[1] - t[1])
    row.update(extra or {})
    return row


def trial(cfg):
    return _trial(cfg)[0]


def _trial(cfg, pose=None):
    """Returns (result row, (R_est, t_est) or None). pose: fixed (R, t) instead of a random one.
    cfg keys: kind ('tag'|'led'), h, ground, jpeg, blur, seed, + tag: fam, outer, backend, glint
    / led: led, mode, glints."""
    rng = np.random.default_rng(cfg["seed"])
    cam = camera.Camera(psf_sigma_px=cfg.get("psf", 0.8), ground_level_fs=cfg.get("ae", 0.30))
    bg = background(cfg["ground"], rng)
    R, t = pose if pose is not None else scene.random_pose(cam, cfg["h"], rng)
    if cfg["kind"] == "tag":
        t_exp = radiometry.exposure_s(cfg["ground"] if cfg["ground"] != "real" else "grass", "none")
        sig = scene.render_signal(cam, bg, cfg["ground"], "none", tag_payload(cfg["fam"], cfg["outer"]), R, t)
        if cfg.get("glint"):
            add_tag_glint(sig, cam, R, t, markers.tag_geometry(cfg["fam"], cfg["outer"])[0], rng)
        scene.add_glints(sig, cam, rng, cfg.get("glints", 0))
        bl, ang = blur_for(cam, rng, t_exp, cfg["blur"])
        img = camera.sensor(sig, cam, rng, bl, ang, cfg["jpeg"])
        det = tag_detector(cfg["fam"], cfg["backend"], cfg.get("dec", 1.0))
        t0 = time.perf_counter()
        dets = det(img)
        dt_ms = (time.perf_counter() - t0) * 1e3
        wrong_raw = sum(d[0] != TAG_ID for d in dets)
        dets = [d for d in dets if detect.accept_tag(d)]
        good = [d for d in dets if d[0] == TAG_ID]
        wrong = len(dets) - len(good)
        sol, ys = None, None
        if good:
            P = markers.tag_object_corners(cfg["fam"], cfg["outer"])
            s = detect.solve_ippe(P, good[0][1], cam.K)
            sol = None if s is None else s[:2]
            ys = detect.similarity_yaw(P, good[0][1], cam.K)
        return result_row(cfg, sol, R, t, dict(wrong_ids=wrong, wrong_ids_raw=wrong_raw, ms=dt_ms), ys),             None if sol is None else (sol[0], sol[1], ys)
    # LED: ON frame, then OFF frame 10 ms later after a small camera rotation
    nm, filt, I = LEDS[cfg["led"]]
    gk = cfg["ground"] if cfg["ground"] != "real" else "grass"
    C = radiometry.led_contrast(I, nm, filt, gk, cfg["h"], cam.fx)
    flux = C / 0.4 * cam.ground_dn10
    t_exp = radiometry.exposure_s(gk, filt)
    bg_on = bg.copy()
    sig_on = scene.render_signal(cam, bg_on, cfg["ground"], filt, LED_PAYLOAD, R, t, flux)
    Rc = small_rotation(rng, np.radians(VIB_DEG_S) * FRAME_DT)
    bg_off = scene.camera_rotation_warp(bg, cam, Rc)
    sig_off = scene.render_signal(cam, bg_off, cfg["ground"], filt, LED_PAYLOAD, Rc @ R, Rc @ t, 0.0)
    n_gl = cfg.get("glints", 0)
    if n_gl:  # half the glints are static (move with the scene), half flicker (water, foliage)
        g_rng = np.random.default_rng(cfg["seed"] + 999)
        tmp_on, tmp_off = np.zeros_like(sig_on), np.zeros_like(sig_on)
        scene.add_glints(tmp_on, cam, g_rng, n_gl // 2)
        tmp_off = scene.camera_rotation_warp(tmp_on, cam, Rc)
        scene.add_glints(tmp_on, cam, rng, n_gl - n_gl // 2)
        scene.add_glints(tmp_off, cam, rng, n_gl - n_gl // 2)
        sig_on += tmp_on; sig_off += tmp_off
    b1, a1 = blur_for(cam, rng, t_exp, cfg["blur"])
    b2, a2 = blur_for(cam, rng, t_exp, cfg["blur"])
    on = camera.sensor(sig_on, cam, rng, b1, a1, cfg["jpeg"])
    off = camera.sensor(sig_off, cam, rng, b2, a2, cfg["jpeg"])
    t0 = time.perf_counter()
    r = detect.detect_leds(on, off, cam.K, cfg.get("mode", "diff"))
    dt_ms = (time.perf_counter() - t0) * 1e3
    sol = None if r is None else (r["R"], r["t"])
    ys = None if r is None else detect.similarity_yaw(markers.LED_LAYOUT[r["idx"]], r["pts"], cam.K)
    row = result_row(cfg, sol, R, t, dict(C=C, t_exp_ms=t_exp * 1e3, ms=dt_ms), ys)
    row["wrong_ids"] = int(r is not None and abs(row["yaw_sim"]) > 10)  # mislabelled constellation
    return row, None if sol is None else (sol[0], sol[1], ys)


def bg_only(cfg):
    """False-positive trial: no payload in view."""
    rng = np.random.default_rng(cfg["seed"])
    cam = camera.Camera()
    bg = background(cfg["ground"], rng)
    if cfg["kind"] == "tag":
        sig = bg * cam.ground_dn10
        scene.add_glints(sig, cam, rng, 30)
        img = camera.sensor(sig, cam, rng, 0.2, 0, 80)
        dets = tag_detector(cfg["fam"], cfg["backend"])(img)
        return dict(cfg, n_false_raw=len(dets), n_false=sum(detect.accept_tag(d) for d in dets))
    nm, filt, I = LEDS[cfg["led"]]
    Rc = small_rotation(rng, np.radians(VIB_DEG_S) * FRAME_DT)
    s_on = bg * cam.ground_dn10
    s_off = scene.camera_rotation_warp(s_on, cam, Rc)
    gl = np.zeros_like(s_on); scene.add_glints(gl, cam, rng, 15)
    s_on = s_on + gl; s_off = s_off + scene.camera_rotation_warp(gl, cam, Rc)
    a, b = np.zeros_like(s_on), np.zeros_like(s_on)
    scene.add_glints(a, cam, rng, 15); scene.add_glints(b, cam, rng, 15)
    on = camera.sensor(s_on + a, cam, rng, 0.2, 0, 80)
    off = camera.sensor(s_off + b, cam, rng, 0.2, 0, 80)
    r = detect.detect_leds(on, off, cam.K, cfg.get("mode", "diff"))
    return dict(cfg, n_false=int(r is not None))


def avg_trial(cfg):
    """Static payload, N frames (independent noise + vibration). Error of the N-frame mean."""
    rng = np.random.default_rng(cfg["seed"])
    cam = camera.Camera()
    R, t = scene.random_pose(cam, cfg["h"], rng)
    ests = []
    for k in range(cfg["N"]):
        sub = dict(cfg, seed=int(rng.integers(1 << 30)))
        r = _trial(sub, (R, t))[1]
        if r is not None:
            ests.append(r)
    row = dict(cfg, n_ok=len(ests))
    if ests:
        tm = np.mean([e[1] for e in ests], 0)
        yaw = np.mean([detect.pose_errors(e[0], e[1], R, t)[2] for e in ests])
        ys = np.angle(np.mean(np.exp(1j * np.array([e[2] for e in ests]))))  # circular mean
        row["yaw_sim"] = float(np.degrees((ys - detect.heading(R) + np.pi) % (2 * np.pi) - np.pi))
        ray = tm / tm[2] * t[2]
        row.update(lat=float(np.hypot(*(tm[:2] - t[:2]))), dz=float(tm[2] - t[2]), yaw=float(yaw),
                   lat_ray=float(np.hypot(*(ray[:2] - t[:2]))))
    return row


def init_worker():
    cv2.setNumThreads(1)


def options(heights=HEIGHTS):
    """The option list of the main sweep."""
    opts = []
    for fam in markers.TAG_FAMILIES:
        opts.append(dict(kind="tag", fam=fam, outer=0.30, backend="pupil", opt=f"B {fam} 30cm pupil"))
    opts.append(dict(kind="tag", fam="tag36h11", outer=0.30, backend="aruco", opt="B tag36h11 30cm aruco"))
    opts.append(dict(kind="tag", fam="tag16h5", outer=0.30, backend="aruco", opt="B tag16h5 30cm aruco"))
    for led in LEDS:
        opts.append(dict(kind="led", led=led, mode="diff", opt=f"A {led} diff"))
    opts.append(dict(kind="led", led="ir940_bp940_200mW", mode="single", opt="A ir940_bp940_200mW single"))
    return opts


EXPS = ["main", "stress", "size", "avg", "false"]


def jobs_for(name, trials):
    J = []
    seed = 0
    def add(base, n):
        nonlocal seed
        for _ in range(n):
            seed += 1
            J.append(dict(base, seed=seed + 10_000_000 * EXPS.index(name)))
    if name == "main":
        for o in options():
            for h in HEIGHTS:
                for g in GROUNDS:
                    add(dict(o, h=h, ground=g, jpeg=80, blur=0.0), trials)
    elif name == "stress":  # one factor at a time at 30 ft, grass + concrete
        base_opts = [o for o in options() if o["opt"] in (
            "B tag36h11 30cm pupil", "B tag16h5 30cm pupil", "B tag25h9 30cm pupil",
            "A red630_nofilt_200mW diff", "A ir940_bp940_200mW diff")]
        for o in base_opts:
            for g in ("grass", "concrete", "asphalt"):
                d = dict(o, h=9.144, ground=g, jpeg=80, blur=0.0)
                for q in (95, 60, 40, 20):
                    add(dict(d, factor="jpeg", level=q, jpeg=q), trials)
                for b in (1, 2, 3, 4, 6):
                    add(dict(d, factor="blur", level=b, blur=float(b)), trials)
                for p in (0.5, 1.2, 1.6, 2.0):
                    add(dict(d, factor="psf", level=p, psf=p), trials)
                add(dict(d, factor="baseline", level=0), trials)
                add(dict(d, factor="glints30", level=30, glints=30), trials)
                if o["kind"] == "tag":
                    add(dict(d, factor="tag_glint", level=1, glint=1), trials)
                    # auto-exposure that protects the tag: ground at 10% instead of 30% of full scale
                    add(dict(d, factor="ae_low", level=0.10, ae=0.10), trials)
    elif name == "size":  # tag size x height
        for fam in markers.TAG_FAMILIES:
            for outer in (0.15, 0.20, 0.25, 0.30, 0.45, 0.60):
                for h in HEIGHTS:
                    add(dict(kind="tag", fam=fam, outer=outer, backend="pupil", opt=f"B {fam} pupil",
                             h=h, ground="concrete", jpeg=80, blur=0.0), trials)
    elif name == "avg":
        for o in options():
            if o["opt"] not in ("B tag36h11 30cm pupil", "B tag16h5 30cm pupil",
                                "A red630_nofilt_200mW diff", "A ir940_bp940_200mW diff"):
                continue
            for h in (6.0, 9.144, 12.0):
                for N in (1, 5, 10, 25):
                    add(dict(o, h=h, ground="grass", jpeg=80, blur=0.0, N=N), max(10, trials // 2))
    elif name == "false":
        for g in GROUNDS:
            for fam in markers.TAG_FAMILIES:
                for be in ("pupil", "aruco"):
                    add(dict(kind="tag", fam=fam, backend=be, ground=g), 4 * trials)
            for led in ("red630_nofilt_200mW", "ir940_bp940_200mW"):
                add(dict(kind="led", led=led, mode="diff", ground=g), 4 * trials)
    return J


def run(name, trials, procs=20):
    import csv
    J = jobs_for(name, trials)
    fn = {"false": bg_only, "avg": avg_trial}.get(name, trial)
    t0 = time.time()
    with Pool(procs, initializer=init_worker) as p:
        rows = p.map(fn, J, chunksize=4)
    keys = sorted({k for r in rows for k in r})
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"{name}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)
    print(f"{name}: {len(rows)} trials in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", nargs="+")
    ap.add_argument("--trials", type=int, default=25)
    ap.add_argument("--procs", type=int, default=20)
    a = ap.parse_args()
    exps = ["main", "stress", "size", "avg", "false"] if a.exp == ["all"] else a.exp
    for e in exps:
        run(e, a.trials, a.procs)
