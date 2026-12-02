"""Render the beacon at several heights and measure what the camera would see.

    python simulate.py [--heights 9,5,3,1.5,1] [--led-mw-sr 50] [--spp 64] [--out results/led_sim.csv]

Per height: render the sunlit scene and the LEDs' own light (scene.py), add them for "on", turn radiance into 8-bit
sensor counts (auto-exposure puts the ground at 30% of full scale, plus read noise), subtract
off from on, find the LED blobs (OpenCV connected components), compare their centroids with the
true projections, and, when all five dots are separate, solve the camera pose with cv2.solvePnP.
One row per height goes into a pandas table (CSV) and is printed. MODELLED, not measured.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

import scene as sc


def to_counts(radiance, gain, noise_dn, rng, psf_px=0.8):
    """Sensor model: lens blur beyond defocus (Gaussian, sigma 0.8 px), linear gain to digital
    counts, Gaussian read noise, 8-bit clipping."""
    blurred = cv2.GaussianBlur(radiance, (0, 0), psf_px)
    return np.clip(blurred * gain + rng.normal(scale=noise_dn, size=radiance.shape), 0, 255)


def blobs(diff, noise_dn):
    """Centroids (x, y) and peaks of connected regions more than 5 noise sigmas above zero."""
    mask = (diff > 5 * noise_dn * np.sqrt(2)).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    out = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < 2:
            continue
        box = np.where(labels[y:y + h, x:x + w] == i, diff[y:y + h, x:x + w], 0).astype(np.float64)
        m = cv2.moments(box)                                         # intensity-weighted centroid
        out.append((x + m["m10"] / m["m00"], y + m["m01"] / m["m00"], float(box.max())))
    return out


def measure(height, args, rng):
    off = sc.render_mono(sc.build(height, leds_on=False, spp=args.spp))                     # sunlit scene
    leds = sc.render_mono(sc.build(height, leds_on=True, sun_on=False, led_mw_sr=args.led_mw_sr, spp=args.spp))
    on = off + leds                                                                          # light adds linearly
    gain = 0.3 * 255 / np.median(off)                       # auto-exposure: ground at 30% of full scale
    on_dn, off_dn = to_counts(on, gain, args.noise, rng), to_counts(off, gain, args.noise, rng)
    found = blobs(on_dn - off_dn, args.noise)
    truth = sc.project(sc.LEDS_MM / 1000, height)
    row = dict(height_m=height, ground_dn=float(np.median(off_dn)), blobs=len(found),
               peak_dn=max((p for *_, p in found), default=0.0))
    row["contrast"] = row["peak_dn"] / row["ground_dn"]
    if len(found) == len(truth):                            # every dot separate: match to truth, then PnP
        pts = np.array([(x, y) for x, y, _ in found])
        order = [int(np.argmin(np.hypot(*(pts - t).T))) for t in truth]
        row["centroid_err_px"] = float(np.hypot(*(pts[order] - truth).T).max())
        ok, rvec, tvec = cv2.solvePnP(sc.LEDS_MM / 1000, pts[order], sc.camera_matrix(), None, flags=cv2.SOLVEPNP_SQPNP)
        if ok:
            cam = (-cv2.Rodrigues(rvec)[0].T @ tvec).ravel()          # camera centre in board coordinates
            row["lateral_err_cm"] = float(np.hypot(cam[0], cam[1]) * 100)
            row["height_err_cm"] = float(abs(cam[2] - height) * 100)
    elif len(found) == 1:                                    # far: all dots merged into one blob,
        x, y, _ = found[0]                                   # whose centroid gives the bearing
        row["centroid_err_px"] = float(np.hypot(x - truth[:, 0].mean(), y - truth[:, 1].mean()))
    row["stage"] = {0: "not seen", 1: "one blob (bearing)", len(truth): "all dots (PnP)"}.get(len(found), "partly merged")
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--heights", default="9,5,3,1.5,1", help="camera heights above the beacon (m)")
    ap.add_argument("--led-mw-sr", type=float, default=50.0, help="on-axis intensity per LED (mW/sr)")
    ap.add_argument("--noise", type=float, default=2.0, help="sensor read noise (DN)")
    ap.add_argument("--spp", type=int, default=64, help="Mitsuba samples per pixel")
    ap.add_argument("--out", default="results/led_sim.csv")
    args = ap.parse_args()
    rng = np.random.default_rng(0)
    table = pd.DataFrame([measure(float(h), args, rng) for h in args.heights.split(",")])
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.out, index=False)
    print(table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
