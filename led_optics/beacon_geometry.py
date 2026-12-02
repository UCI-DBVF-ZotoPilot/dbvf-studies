"""Generate rigid beacon geometry and camera-facing poses for synthetic fixtures."""

import argparse
import itertools
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.spatial.transform import Rotation


FACING_LIMIT_DEG = 89.0
# Template v0.2.1 layout, millimetres from board centre. Canonical copy: dbvf-beacon
# device/hardware/beacon_layout_v0.2.json. Keep the two in step.
LED_NAMES = ("A", "B", "C", "D", "E")
LED_XYZ_MM = np.array([
    [19.0, 19.3, 0.0],
    [-19.9, 12.0, 0.0],
    [-22.6, -17.9, 0.0],
    [21.3, -15.3, 0.0],
    [-2.6, 20.5, 15.0],
])
BOARD_CORNERS_M = np.array([
    [-25, -25, 0], [25, -25, 0], [25, 25, 0], [-25, 25, 0],
]) / 1000
BOARD_NORMAL = np.array([0.0, 0.0, 1.0])


def vector3(values, name):
    vector = np.asarray(values, dtype=float)
    if vector.shape != (3,) or not np.isfinite(vector).all():
        raise ValueError(f"{name} must contain three finite numbers.")
    return vector


def _clamp_rotation(requested, view_direction):
    """Limit the requested XYZ controls and cap the combined viewing angle.

    XYZ are active rotations applied about fixed X, then Y, then Z.
    If the result faces too far away, apply the smallest additional rigid
    rotation that brings its normal inside the view cone.
    """
    limited = np.clip(requested, -FACING_LIMIT_DEG, FACING_LIMIT_DEG)
    rotation = Rotation.from_euler("xyz", limited, degrees=True)
    normal = rotation.apply(BOARD_NORMAL)
    axis = np.cross(normal, view_direction)
    sine = np.linalg.norm(axis)
    before = np.degrees(np.arctan2(sine, normal @ view_direction))
    if before > FACING_LIMIT_DEG:
        # A precisely backward normal has two possible correction directions.
        # Pick a consistent axis from the requested board frame in that case.
        correction_axis = axis / sine if sine > 1e-12 else rotation.as_matrix()[:, 0]
        correction = np.deg2rad(before - FACING_LIMIT_DEG + 1e-10)
        rotation = Rotation.from_rotvec(correction_axis * correction) * rotation

    return rotation, limited, float(before)


def make_pose(angles_xyz_deg, camera_world_m, board_world_m=(0, 0, 0), *, layout="raised"):
    """Build one geometry record. World coordinates use metres and +Z faces the baseline camera."""
    if layout not in ("flat", "raised"):
        raise ValueError("Layout must be flat or raised.")
    requested = vector3(angles_xyz_deg, "XYZ angles")
    camera = vector3(camera_world_m, "Camera position")
    center = vector3(board_world_m, "Board position")
    view = camera - center
    distance = np.linalg.norm(view)
    if not np.isfinite(distance) or distance == 0:
        raise ValueError("The camera must have a finite, nonzero distance from the board centre.")
    view /= distance

    rotation, limited, before = _clamp_rotation(requested, view)
    normal = rotation.apply(BOARD_NORMAL)
    angle = np.degrees(np.arctan2(np.linalg.norm(np.cross(normal, view)), normal @ view))
    led_points = LED_XYZ_MM / 1000
    if layout == "flat":
        led_points[:, 2] = 0

    return {
        "layout": layout,
        "requested_xyz_deg": requested.tolist(),
        "limited_xyz_deg": limited.tolist(),
        "face_angle_before_clamp_deg": before,
        "face_angle_deg": float(angle),
        "facing_clamped": before > FACING_LIMIT_DEG,
        "axis_controls_clamped": not np.array_equal(limited, requested),
        "board_center_world_m": center.tolist(),
        "camera_center_world_m": camera.tolist(),
        "range_to_camera_m": float(distance),
        "rotation_world_from_board": rotation.as_matrix().tolist(),
        "front_normal_world": normal.tolist(),
        "led_centers_world_m": dict(zip(LED_NAMES, (rotation.apply(led_points) + center).tolist(), strict=True)),
        "board_corners_world_m": (rotation.apply(BOARD_CORNERS_M) + center).tolist(),
    }


def camera_positions(ranges_ft, off_axis_angles, azimuth_angles):
    """Place a camera on the viewing hemisphere using slant range and azimuth."""
    for distance, off_axis in itertools.product(ranges_ft, off_axis_angles):
        elevation_from_z = np.deg2rad(off_axis)
        # Azimuth at the pole does not change the camera position.
        azimuths = [0] if off_axis == 0 else azimuth_angles
        for azimuth in azimuths:
            azimuth = np.deg2rad(azimuth)
            lateral = np.sin(elevation_from_z)
            yield distance * 0.3048 * np.array([
                lateral * np.cos(azimuth),
                lateral * np.sin(azimuth),
                np.cos(elevation_from_z),
            ])


def iter_poses(x_angles, y_angles, z_angles, cameras, board_center, layouts):
    """Generate a Cartesian grid with one rigid transform per fixture."""
    for number, (angles, camera, layout) in enumerate(itertools.product(
        itertools.product(x_angles, y_angles, z_angles), cameras, layouts
    )):
        pose = make_pose(angles, camera, board_center, layout=layout)
        yield {"pose_id": number, **pose}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--x-deg", nargs="+", type=float, default=[0, -45, 45, -89, 89])
    parser.add_argument("--y-deg", nargs="+", type=float, default=[0, -45, 45, -89, 89])
    parser.add_argument("--z-deg", nargs="+", type=float, default=[0, 45])
    parser.add_argument("--ranges-ft", nargs="+", type=float, default=[3, 30])
    parser.add_argument("--view-off-axis-deg", nargs="+", type=float, default=[0, 32])
    parser.add_argument("--view-azimuth-deg", nargs="+", type=float, default=[0, 45])
    parser.add_argument("--board-center-m", nargs=3, type=float, default=[0, 0, 0])
    parser.add_argument("--layout", choices=("flat", "raised", "both"), default="both")
    parser.add_argument("--output", type=Path, default=Path("results/beacon-poses.jsonl"))
    args = parser.parse_args()
    if not np.isfinite([
        *args.x_deg, *args.y_deg, *args.z_deg, *args.ranges_ft, *args.view_off_axis_deg,
        *args.view_azimuth_deg, *args.board_center_m,
    ]).all():
        parser.error("Angles, ranges and board position must be finite.")
    if min(args.ranges_ft) <= 0:
        parser.error("Ranges must be positive.")
    if any(not 0 <= angle <= FACING_LIMIT_DEG for angle in args.view_off_axis_deg):
        parser.error("Camera off-axis angles must be in [0, 89] degrees.")

    cameras = list(camera_positions(args.ranges_ft, args.view_off_axis_deg, args.view_azimuth_deg))
    if any(np.linalg.norm(cam - args.board_center_m) == 0 for cam in cameras):
        parser.error("The camera and board centre cannot coincide.")
    layouts = ("flat", "raised") if args.layout == "both" else (args.layout,)
    records = iter_poses(args.x_deg, args.y_deg, args.z_deg, cameras, args.board_center_m, layouts)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    count = clamped = 0
    with TemporaryDirectory(dir=args.output.parent) as temp:
        staged = Path(temp) / "poses.jsonl"
        with staged.open("w", encoding="utf-8") as file:
            for pose in records:
                file.write(json.dumps(pose, allow_nan=False, separators=(",", ":")) + "\n")
                count += 1
                clamped += pose["facing_clamped"] or pose["axis_controls_clamped"]
        staged.replace(args.output)
    print(f"Wrote {count} poses ({clamped} clamped) to {args.output.resolve()}")


if __name__ == "__main__":
    main()

