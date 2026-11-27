"""Final approach (1-3 m): LEDs alone, a 30 cm tag36h11 alone, and both on one lid (REPORT section 11.4).

Lids:
  'led'    - the five LEDs on the matte-black lid (Option A);
  'tag'    - tag36h11, 30 cm including the quiet zone, on the grey lid (Option B);
  'hybrid' - the same tag, with the five LEDs mounted in its white quiet zone. Every LED of
             the layout has |x| or |y| = 0.14 m, inside the quiet-zone band 0.12-0.15 m, so the
             black square and the code are untouched. LED bodies are 6 mm dark squares (rho 0.10).
  'hybrid20' - a 20 cm tag36h11 in the centre (|x|, |y| <= 0.10 m) and the five LEDs outside it
             on the matte-black lid, all inside the same 30 x 30 cm area.

One trial = an ON frame, then an OFF frame 10 ms later after a small camera rotation, with 30
glints (scene.GlintField). Per trial, every available estimate is scored:
  'led'   - LED constellation from the ON-OFF pair (detect.detect_leds);
  'tag'   - the tag in the OFF frame (LEDs dark), or in the ON frame if the OFF frame fails;
  'joint' - one IPPE over the 4 tag corners + the LED points, all from the ON frame;
  'any'   - tag if available, else joint, else led (availability of the hybrid system; the tag's
            corners are the most precise points, so it goes first).
Yaw is reported two ways: the 2-D similarity fit, and the PnP rotation (better close up).

Factors: baseline; 'tag_glint' (sun highlight on a glossy tag); 'blur4' (4 px extra motion blur).
Exposure: auto-exposure with the ground at 30% of full scale ('ground'), or metered on the tag
('tag'): white paper at 70% of full scale, whatever the ground. On asphalt that puts the ground at
about 6% of full scale. Paper must not clip on the hybrid lid: an LED on clipped white paper adds
nothing to the ON-OFF difference.

usage: python -m experiments.hybrid [--trials 25] [--procs 6]   -> results/hybrid.csv
"""
import argparse
import csv
import os
import time
from multiprocessing import Pool

import numpy as np

from experiments import sweep
from mc import camera, detect, markers, radiometry, scene

FAM, OUTER = "tag36h11", 0.30
LED_NM, LED_FILT, LED_I = 630, "none", 0.2       # unfiltered red, 200 mW/sr
HEIGHTS = (1.0, 2.0, 3.0)
_lids = {}


def lid(kind):
    if kind not in _lids:
        if kind == "led":
            _lids[kind] = sweep.LED_PAYLOAD
        elif kind == "tag":
            _lids[kind] = sweep.tag_payload(FAM, OUTER)
        elif kind == "hybrid20":
            tex = markers.tag_texture(FAM, sweep.TAG_ID, 0.20, 0.40)
            tex[tex == np.float32(radiometry.RHO_PAYLOAD_BODY)] = radiometry.RHO_BLACK_TONER   # black lid
            _lids[kind] = scene.Payload(tex, leds=markers.LED_LAYOUT)
        else:
            px = 4000                                    # texture pixels per metre
            tex = markers.tag_texture(FAM, sweep.TAG_ID, OUTER, 0.40, px)
            for x, y in markers.LED_LAYOUT:              # LED packages, 6 mm, dark
                u, v = int(round((x + 0.20) * px)), int(round((y + 0.20) * px))
                tex[v - 12:v + 12, u - 12:u + 12] = 0.10
            _lids[kind] = scene.Payload(tex, leds=markers.LED_LAYOUT)
    return _lids[kind]


def score(name, R, t, Rt, tt, obj_xy, pts, K):
    ray = t / t[2] * tt[2]
    ys = detect.similarity_yaw(obj_xy, pts, K)
    wrap = lambda a: float(np.degrees((a + np.pi) % (2 * np.pi) - np.pi))
    return dict(method=name, lat_cm=float(np.hypot(*(ray[:2] - tt[:2]))) * 100,
                yaw_sim=wrap(ys - detect.heading(Rt)), yaw_pnp=wrap(detect.heading(R) - detect.heading(Rt)),
                dz_cm=float(t[2] - tt[2]) * 100)


def trial(cfg):
    rng = np.random.default_rng(cfg["seed"])
    fs = 0.30 if cfg["ae"] == "ground" else 0.70 * radiometry.effective_reflectance(cfg["ground"]) / radiometry.RHO_WHITE_PAPER
    cam = camera.Camera(ground_level_fs=fs)
    bg = sweep.background(cfg["ground"], rng)
    R, t = scene.random_pose(cam, cfg["h"], rng)
    pay = lid(cfg["lid"])
    has_led, has_tag = cfg["lid"] != "tag", cfg["lid"] != "led"
    outer = 0.20 if cfg["lid"] == "hybrid20" else OUTER
    flux = radiometry.led_contrast(LED_I, LED_NM, LED_FILT, cfg["ground"], cfg["h"], cam.fx) / 0.4 * cam.ground_dn10
    t_exp = radiometry.exposure_s(cfg["ground"], "none")
    glints = scene.GlintField(cam, np.random.default_rng(cfg["seed"] + 7), 30)
    Rc = sweep.small_rotation(rng, np.radians(sweep.VIB_DEG_S) * sweep.FRAME_DT)
    edge = markers.tag_geometry(FAM, outer)[0]
    frames = []
    for Rk, bgk, on in ((np.eye(3), bg, 1), (Rc, scene.camera_rotation_warp(bg, cam, Rc), 0)):
        sig = scene.render_signal(cam, bgk, cfg["ground"], "none", pay, Rk @ R, Rk @ t, flux * on * has_led)
        if has_tag and cfg["factor"] == "tag_glint":
            sweep.add_tag_glint(sig, cam, Rk @ R, Rk @ t, edge, np.random.default_rng(cfg["seed"] + 11))
        glints.render(sig, cam, Rk)
        glints.step()
        bl, ang = sweep.blur_for(cam, rng, t_exp, 4.0 if cfg["factor"] == "blur4" else 0.0)
        frames.append(camera.sensor(sig, cam, rng, bl, ang, 80))
    on_img, off_img = frames
    out = {}
    if has_led:
        r = detect.detect_leds(on_img, off_img, cam.K)
        if r is not None:
            out["led"] = score("led", r["R"], r["t"], R, t, markers.LED_LAYOUT[r["idx"]], r["pts"], cam.K)
            led_r = r
    if has_tag:
        det = sweep.tag_detector(FAM, "pupil")
        P = markers.tag_object_corners(FAM, outer)
        tag_on = [d for d in det(on_img) if detect.accept_tag(d) and d[0] == sweep.TAG_ID]
        tag_off = [d for d in det(off_img) if detect.accept_tag(d) and d[0] == sweep.TAG_ID]
        for dets, Rt, tt in ((tag_off, Rc @ R, Rc @ t), (tag_on, R, t)):
            if dets:
                s = detect.solve_ippe(P, dets[0][1], cam.K)
                if s is not None:
                    out["tag"] = score("tag", s[0], s[1], Rt, tt, P, dets[0][1], cam.K)
                    break
        if has_led and "led" in out and tag_on:
            obj = np.vstack([P, np.column_stack([markers.LED_LAYOUT[led_r["idx"]], np.zeros(len(led_r["idx"]))])])
            img = np.vstack([tag_on[0][1], led_r["pts"]])
            s = detect.solve_ippe(obj, img, cam.K)
            if s is not None:
                out["joint"] = score("joint", s[0], s[1], R, t, obj, img, cam.K)
        cfg = dict(cfg, tag_on=bool(tag_on), tag_off=bool(tag_off))
    for m in ("tag", "joint", "led"):
        if m in out:
            out["any"] = dict(out[m], method="any", source=m)
            break
    methods = ["led"] if cfg["lid"] == "led" else ["tag"] if cfg["lid"] == "tag" else ["led", "tag", "joint", "any"]
    return [dict(cfg, detected=m in out, **out.get(m, {"method": m})) for m in methods]


def jobs(n):
    J, seed = [], 90_000_000
    for kind in ("led", "tag", "hybrid", "hybrid20"):
        for ae in ("ground", "tag"):
            for factor in ("baseline", "tag_glint", "blur4"):
                if kind == "led" and factor == "tag_glint":
                    continue
                for h in HEIGHTS:
                    for g in ("grass", "concrete", "asphalt"):
                        for _ in range(n):
                            seed += 1
                            J.append(dict(lid=kind, ae=ae, factor=factor, h=h, ground=g, seed=seed))
    return J


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=25)
    ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    J = jobs(a.trials)
    t0 = time.time()
    with Pool(a.procs, initializer=sweep.init_worker) as p:
        rows = [r for rs in p.map(trial, J, chunksize=4) for r in rs]
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(sweep.OUT, "hybrid.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)
    print(f"hybrid: {len(J)} trials in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
