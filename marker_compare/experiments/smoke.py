"""Smoke test: render one tag frame and one LED ON/OFF pair, detect, print errors; save images."""
import os
import cv2
import numpy as np
from mc import camera, scene, markers, detect, radiometry

cam = camera.Camera()
rng = np.random.default_rng(1)
out = os.path.join(scene.WORK, "smoke"); os.makedirs(out, exist_ok=True)
for h in (3.0, 9.144):
    bg = scene.make_background("grass", (cam.height, cam.width), rng)
    R = scene.rot_xyz(0.05, -0.03, 0.0); t = np.array([0.3, -0.2, h])
    for fam in markers.TAG_FAMILIES:
        pl = scene.Payload(markers.tag_texture(fam, 7, 0.30))
        sig = scene.render_signal(cam, bg, "grass", "none", pl, R, t)
        img = camera.sensor(sig, cam, rng)
        cv2.imwrite(os.path.join(out, f"tag_{fam}_{h:.0f}m.png"), img)
        P = markers.tag_object_corners(fam, 0.30)
        truth = cv2.projectPoints(P, cv2.Rodrigues(R)[0], t, cam.K, None)[0].reshape(4, 2)
        for be in ("pupil", "aruco"):
            dets = detect.TagDetector(fam, be)(img)
            for i, c, ham, _margin in dets:   # TagDetector also returns the decision margin
                sol = detect.solve_ippe(P, c, cam.K)
                print(h, fam, be, i, "corner err px", np.abs(c - truth).max().round(2),
                      "pose err", np.round(detect.pose_errors(sol[0], sol[1], R, t), 4))
            if not dets:
                print(h, fam, be, "no detection")
    leds = scene.Payload(np.full((400, 400), radiometry.RHO_PAYLOAD_BODY, np.float32), leds=markers.LED_LAYOUT)
    for name, nm, filt, I in [("red630", 630, "none", 0.2), ("ir940", 940, "bp940", 0.2), ("red630_5mW", 630, "none", 0.005)]:
        C = radiometry.led_contrast(I, nm, filt, "grass", h, cam.fx)
        flux = C / 0.4 * cam.ground_dn10
        on = camera.sensor(scene.render_signal(cam, bg, "grass", filt, leds, R, t, flux), cam, rng)
        off = camera.sensor(scene.render_signal(cam, bg, "grass", filt, leds, R, t, 0), cam, rng)
        cv2.imwrite(os.path.join(out, f"led_{name}_{h:.0f}m_on.png"), on)
        r = detect.detect_leds(on, off, cam.K)
        print(h, name, f"C={C:.2f}", None if r is None else (r["idx"], np.round(detect.pose_errors(r["R"], r["t"], R, t), 4)))
