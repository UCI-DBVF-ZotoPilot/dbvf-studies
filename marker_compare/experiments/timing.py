"""Per-frame compute time on this PC, single thread (cv2.setNumThreads(1), pupil nthreads=1).

usage: python -m experiments.timing     -> results/timing.csv
"""
import csv
import os
import platform
import time

import cv2
import numpy as np

from experiments import sweep
from mc import camera, detect, markers, radiometry, scene

cv2.setNumThreads(1)
REPS = 30


def bench(fn, reps=REPS):
    fn()  # warm-up
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter(); fn(); ts.append(time.perf_counter() - t0)
    return 1e3 * float(np.median(ts))


def main():
    rows = []
    rng = np.random.default_rng(0)
    for (W, H) in ((1280, 800), (1280, 720)):
        cam = camera.Camera(width=W, height=H)
        for h in (3.0, 9.144):
            bg = scene.make_background("grass", (H, W), rng)
            R, t = scene.random_pose(cam, h, rng)
            ok, buf = cv2.imencode(".jpg", camera.sensor(bg * cam.ground_dn10, cam, rng, jpeg_quality=100),
                                   [cv2.IMWRITE_JPEG_QUALITY, 80])
            rows.append(dict(res=f"{W}x{H}", h=h, step="MJPEG decode (libjpeg-turbo)",
                             ms=bench(lambda: cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE))))
            for fam in markers.TAG_FAMILIES:
                sig = scene.render_signal(cam, bg, "grass", "none", sweep.tag_payload(fam, 0.30), R, t)
                img = camera.sensor(sig, cam, rng)
                for be, dec in (("pupil", 1.0), ("pupil", 2.0), ("aruco", 1.0)):
                    det = detect.TagDetector(fam, be, dec)
                    n = len([d for d in det(img) if d[0] == sweep.TAG_ID])
                    rows.append(dict(res=f"{W}x{H}", h=h, step=f"{fam} {be} decimate={dec:g}",
                                     ms=bench(lambda: det(img)), found=n))
            nm, filt, I = sweep.LEDS["ir940_bp940_200mW"]
            flux = radiometry.led_contrast(I, nm, filt, "grass", h, cam.fx) / 0.4 * cam.ground_dn10
            on = camera.sensor(scene.render_signal(cam, bg, "grass", filt, sweep.LED_PAYLOAD, R, t, flux), cam, rng)
            off = camera.sensor(scene.render_signal(cam, bg, "grass", filt, sweep.LED_PAYLOAD, R, t, 0), cam, rng)
            for mode in ("diff", "single"):
                rows.append(dict(res=f"{W}x{H}", h=h, step=f"LED constellation {mode}",
                                 ms=bench(lambda: detect.detect_leds(on, off, cam.K, mode)),
                                 found=int(detect.detect_leds(on, off, cam.K, mode) is not None)))
            rows.append(dict(res=f"{W}x{H}", h=h, step="LED blink transition (both signs)",
                             ms=bench(lambda: detect.detect_transition(off, on, cam.K))))
            rows.append(dict(res=f"{W}x{H}", h=h, step="  of which: registration (phase corr.)",
                             ms=bench(lambda: detect.register_shift(on, off))))
            P = markers.tag_object_corners("tag36h11", 0.30)
            c = cv2.projectPoints(P, cv2.Rodrigues(R)[0], t, cam.K, None)[0].reshape(4, 2)
            rows.append(dict(res=f"{W}x{H}", h=h, step="solvePnP IPPE (4 pts)",
                             ms=bench(lambda: detect.solve_ippe(P, c, cam.K), 200)))
    os.makedirs(sweep.OUT, exist_ok=True)
    with open(os.path.join(sweep.OUT, "timing.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, ["res", "h", "step", "ms", "found"])
        w.writeheader(); w.writerows(rows)
    print(platform.processor())
    for r in rows:
        print(f"{r['res']} h={r['h']:5.2f} {r['step']:42s} {r['ms']:7.2f} ms  found={r.get('found', '')}")


if __name__ == "__main__":
    main()
