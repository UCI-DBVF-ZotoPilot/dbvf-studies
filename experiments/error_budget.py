"""System-level lateral and yaw error budget around the vision measurement.

Every non-vision term is an *angle* error of the camera's line of sight. An angle error dtheta
moves the computed target position on the ground by h * dtheta (small angles), so these terms
grow linearly with altitude, and shrink as the drone descends.

All inputs are ASSUMPTIONS (1-sigma); change them here. Prints markdown tables.
usage: python -m experiments.error_budget [--vision-lat-cm 0.3] [--vision-yaw-deg 0.5]
"""
import argparse

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--vision-lat-cm", type=float, default=0.3, help="1-sigma vision lateral error at 9.1 m")
ap.add_argument("--vision-yaw-deg", type=float, default=0.5, help="1-sigma vision yaw error at 9.1 m")
a = ap.parse_args()

FX = 914.0
H = [3.0, 6.0, 9.144, 12.0]
RATE = np.radians(10.0)        # 1-sigma body angular rate in hover with gusts (rad/s)

# (name, kind, value, note). kind 'angle' = rad of line-of-sight error; 'px' = image pixels;
# 'frac_offset' = fraction of the target's lateral offset (assume offset = 0.3 * h, near centre).
TERMS_CAL = [
    ("Camera-IMU time offset, after calibration (3 ms jitter)", "angle", RATE * 0.003,
     "UVC gives host arrival time only; constant latency calibrated out, jitter remains"),
    ("Mount misalignment after calibration (0.1 deg)", "angle", np.radians(0.1), "calibrated against RTK on the bench"),
    ("Mount flex / vibration (0.05 deg)", "angle", np.radians(0.05), "rigid bracket, no gimbal"),
    ("EKF attitude error (0.2 deg roll/pitch)", "angle", np.radians(0.2), "typical EKF3 level accuracy in hover"),
    ("Principal point residual (0.5 px)", "px", 0.5, "after a checkerboard calibration"),
    ("Distortion residual (0.2 px)", "px", 0.2, "after calibration; worst at the image edge"),
    ("Focal length error (0.5%)", "frac_offset", 0.005, "scales the measured offset"),
]
TERMS_RAW = [
    ("Camera-IMU time offset, uncalibrated (20 ms)", "angle", RATE * 0.020,
     "exposure + readout + MJPEG + USB latency ignored"),
    ("Mount misalignment, uncalibrated (1 deg)", "angle", np.radians(1.0), "bracket as built"),
    ("Mount flex / vibration (0.05 deg)", "angle", np.radians(0.05), ""),
    ("EKF attitude error (0.2 deg roll/pitch)", "angle", np.radians(0.2), ""),
    ("Principal point, nominal centre (10 px)", "px", 10.0, "no calibration"),
    ("Distortion, uncorrected (5 px at 0.3 of field)", "px", 5.0, "M12 70 deg lenses have strong barrel"),
    ("Focal length, nominal (3%)", "frac_offset", 0.03, ""),
]


def cm(kind, v, h):
    if kind == "angle":
        return 100 * h * v
    if kind == "px":
        return 100 * h * v / FX
    return 100 * v * 0.3 * h


def table(terms, title):
    print(f"\n#### {title}\n")
    print("| Term (1-sigma) | " + " | ".join(f"{h:g} m" for h in H) + " | Note |")
    print("|---|" + "---|" * len(H) + "---|")
    tot = np.zeros(len(H))
    vis = np.array([a.vision_lat_cm * h / 9.144 for h in H])  # vision lateral error ~ h (pixel footprint)
    rows = [("Vision (this study, scaled by h)", vis, "from the simulation")]
    for name, kind, v, note in terms:
        rows.append((name, np.array([cm(kind, v, h) for h in H]), note))
    for name, vals, note in rows:
        tot += vals ** 2
        print(f"| {name} | " + " | ".join(f"{x:.2f}" for x in vals) + f" | {note} |")
    print("| **Root-sum-square, cm** | " + " | ".join(f"**{np.sqrt(x):.2f}**" for x in tot) + " | |")
    print("| **~95% (2 sigma), cm** | " + " | ".join(f"**{2 * np.sqrt(x):.2f}**" for x in tot) + " | |")


table(TERMS_CAL, "Lateral error budget, calibrated system (cm)")
table(TERMS_RAW, "Lateral error budget, uncalibrated system (cm)")

print("\n#### Yaw error budget (deg, 1-sigma, independent of altitude)\n")
yaw = [("Vision yaw (this study, 9.1 m)", a.vision_yaw_deg), ("Camera mount yaw after calibration", 0.2),
       ("Camera-IMU time offset x yaw rate (3 ms x 10 deg/s)", 0.03)]
print("| Term | deg |\n|---|---|")
for n, v in yaw:
    print(f"| {n} | {v:.2f} |")
r = np.sqrt(sum(v ** 2 for _, v in yaw))
print(f"| **RSS** | **{r:.2f}** |\n| **~95%** | **{2 * r:.2f}** |")
