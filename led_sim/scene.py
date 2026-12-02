"""Mitsuba scene: the 50 mm LED beacon on sunlit ground, seen by the downward OV9281 camera.

Units: metres and watts (broadband, mono). An LED is a small flat disk emitter; its on-axis
intensity I (W/sr) sets its radiance L = I / (pi r^2). Spectral effects (660 nm LEDs against
sunlight, filters, sensor QE) are handled by dbvf-beacon's link budget, not here.
"""
from __future__ import annotations

import mitsuba as mi
import numpy as np

mi.set_variant("scalar_rgb")

W, H, HFOV = 1280, 800, 70.0                     # OV9281 image size and horizontal field of view
FX = W / 2 / np.tan(np.radians(HFOV / 2))        # focal length in pixels (914)
FOCAL_M, F_NUMBER, FOCUS_M = FX * 3e-6, 2.0, 3.0 # 3 um pixels -> 2.74 mm lens at f/2, focused at 3 m
LED_RADIUS = 1e-3                                # emitting disk radius (m)

# LED positions on the board (mm, board centre = origin; E is raised on a 15 mm post).
# Canonical copy: dbvf-beacon device/hardware/beacon_layout_v0.2.json. Keep the two in step.
LEDS_MM = np.array([[19.0, 19.3, 0.0], [-19.9, 12.0, 0.0], [-22.6, -17.9, 0.0], [21.3, -15.3, 0.0], [-2.6, 20.5, 15.0]])


def build(height_m: float, leds_on: bool, sun_on: bool = True, led_mw_sr: float = 50.0, sun_w_m2: float = 1000.0,
          ground_albedo: float = 0.2, spp: int = 64) -> mi.Scene:
    """Camera `height_m` above the board, looking straight down; sun 30 deg from vertical.
    Light adds linearly, so render the sun and the LEDs as separate scenes and sum the images:
    each render then spends its samples on its own light (a tiny LED next to the sun would
    otherwise steal light samples and make the ground noisy)."""
    led_radiance = led_mw_sr / 1000 / (np.pi * LED_RADIUS ** 2)
    scene = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 2},      # direct light only: sun and LEDs
        "camera": {                                          # thin lens: physical defocus away from 3 m
            "type": "thinlens", "fov": HFOV, "fov_axis": "x",
            "aperture_radius": FOCAL_M / F_NUMBER / 2, "focus_distance": FOCUS_M,
            "to_world": mi.ScalarTransform4f().look_at(origin=[0, 0, height_m], target=[0, 0, 0], up=[0, 1, 0]),
            "film": {"type": "hdrfilm", "width": W, "height": H, "rfilter": {"type": "box"}},
            "sampler": {"type": "independent", "sample_count": spp},
        },
        "sun": {"type": "directional", "direction": [0.3, 0.4, -0.866],
                "irradiance": {"type": "rgb", "value": sun_w_m2 if sun_on else 0.0}},
        "ground": {"type": "rectangle", "to_world": mi.ScalarTransform4f().scale(50),
                   "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": ground_albedo}}},
        "board": {"type": "rectangle",
                  "to_world": mi.ScalarTransform4f().translate([0, 0, 1e-4]).scale(0.025),   # 50 x 50 mm
                  "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": 0.05}}},   # black mask
    }
    for k, (x, y, z) in enumerate(LEDS_MM / 1000):
        disk = {"type": "disk",
                "to_world": mi.ScalarTransform4f().translate([x, y, z + 2e-4]).scale(LED_RADIUS),
                "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": 0.1}}}
        if leds_on:
            disk["emitter"] = {"type": "area", "radiance": {"type": "rgb", "value": led_radiance}}
        scene[f"led{k}"] = disk
    return mi.load_dict(scene)


def render_mono(scene: mi.Scene, seed: int = 0) -> np.ndarray:
    """Render and average the RGB channels into one mono image (H, W). Render the on and off
    frames with the same seed: their sampling noise is then identical and cancels in on - off."""
    return np.asarray(mi.render(scene, seed=seed)).mean(axis=2).astype(np.float32)


def project(points_m: np.ndarray, height_m: float) -> np.ndarray:
    """Pixel position (column, row; pixel centres at integers, as OpenCV reports centroids) of
    board points for the camera in build(): world +x to the right, world +y up the image.
    Checked against rendered LEDs to about 0.1 px."""
    depth = height_m - points_m[:, 2]
    u = W / 2 + FX * points_m[:, 0] / depth - 0.5
    v = H / 2 - FX * points_m[:, 1] / depth - 0.5
    return np.column_stack([u, v])


def camera_matrix() -> np.ndarray:
    """OpenCV intrinsics matching project(). The camera looks straight down, so its pose in board
    coordinates is a 180 deg turn about x at (0, 0, height): solvePnP recovers that from the dots."""
    return np.array([[FX, 0, W / 2 - 0.5], [0, FX, H / 2 - 0.5], [0, 0, 1.0]])
