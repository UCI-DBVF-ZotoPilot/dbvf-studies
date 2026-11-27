"""Compare a bare LED with a round recessed opening using linear optical power."""

import argparse
import csv
import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import drjit as dr
import mitsuba as mi
import numpy as np
from scipy.special import ndtr


MM = 0.001
FEET = 0.3048
WIDTH = 1280
HEIGHT = 800
PRINCIPAL_POINT = np.array([(WIDTH - 1) / 2, (HEIGHT - 1) / 2])


@dataclass(frozen=True)
class Spot:
    power_fraction: float
    centroid_xy: np.ndarray
    rms_xy: np.ndarray
    peak_fraction: float
    image: np.ndarray
    origin_xy: np.ndarray


def disk_samples(radius, rings, azimuths):
    """Equal-area samples on an XY disk. Opposite samples remain paired."""
    radius_by_ring = radius * np.sqrt((np.arange(rings) + 0.5) / rings)
    theta = (np.arange(azimuths)[None, :] + (np.arange(rings)[:, None] % 2) / 2) * (
        2 * np.pi / azimuths
    )
    x = (radius_by_ring[:, None] * np.cos(theta)).ravel()
    y = (radius_by_ring[:, None] * np.sin(theta)).ravel()
    return np.column_stack((x, y, np.zeros_like(x)))


def aperture_scene(opening_radius, recess, maximum_distance):
    """Model the exit of a coaxial, straight round bore as an opaque annulus."""
    count = 256
    theta = np.linspace(0, 2 * np.pi, count, endpoint=False)
    radii = np.repeat([opening_radius, 2 * maximum_distance], count)
    vertices = np.column_stack((
        radii * np.tile(np.cos(theta), 2),
        radii * np.tile(np.sin(theta), 2),
        np.full(2 * count, recess),
    )).astype(np.float32)
    faces = []
    for left in range(count):
        right = (left + 1) % count
        faces.extend(((left, right, count + right), (left, count + right, count + left)))

    mesh = mi.Mesh("opaque printed face", len(vertices), len(faces))
    params = mi.traverse(mesh)
    params["vertex_positions"] = vertices.ravel()
    params["faces"] = np.asarray(faces, dtype=np.uint32).ravel()
    params.update()
    return mi.load_dict({"type": "scene", "printed_face": mesh})


def trace_source(scene, sources, pupil_offsets, camera_center, pupil_area):
    """Integrate direct Lambertian power across a planar entrance pupil.

    Returns power per emitter sample as a fraction of all radiant power emitted
    into the forward hemisphere. The two parallel planes share the same cosine.
    """
    pupil_points = camera_center + pupil_offsets
    rays = pupil_points[None, :, :] - sources[:, None, :]
    distances = np.linalg.norm(rays, axis=2)
    directions = rays / distances[:, :, None]
    cosines = directions[:, :, 2]
    weights = cosines**2 / distances**2 * pupil_area / (
        math.pi * len(sources) * len(pupil_offsets)
    )
    visible = np.array([
        [not scene.ray_test(mi.Ray3f(mi.Point3f(*source), mi.Vector3f(*direction)))
         for direction in source_rays]
        for source, source_rays in zip(sources, directions, strict=True)
    ])
    return weights.sum(axis=1), np.sum(weights * visible, axis=1)


def project(sources, camera_center, focal_length_px):
    relative = sources - camera_center
    # Camera looks along world -Z, with world +Y going up in the image.
    return PRINCIPAL_POINT + relative[:, :2] * np.array([1, -1]) * (
        focal_length_px / -relative[:, 2, None]
    )


def measure_spot(projected, power, sigma):
    """Distribute flux through a Gaussian PSF and integrate over actual pixels."""
    first = np.maximum(np.floor(projected.min(axis=0) - 7 * sigma).astype(int), 0)
    last = np.minimum(np.ceil(projected.max(axis=0) + 7 * sigma).astype(int), [WIDTH - 1, HEIGHT - 1])
    x = np.arange(first[0], last[0] + 1)
    y = np.arange(first[1], last[1] + 1)
    if not x.size or not y.size:
        return Spot(0, np.full(2, np.nan), np.full(2, np.nan), 0, np.zeros((0, 0)), first)

    x_edges = np.arange(first[0], last[0] + 2) - 0.5
    y_edges = np.arange(first[1], last[1] + 2) - 0.5
    px = np.diff(ndtr((x_edges[None, :] - projected[:, 0, None]) / sigma), axis=1)
    py = np.diff(ndtr((y_edges[None, :] - projected[:, 1, None]) / sigma), axis=1)
    image = py.T @ (power[:, None] * px)
    marginals = (image.sum(axis=0), image.sum(axis=1))
    total = float(image.sum())
    if not total:
        return Spot(0, np.full(2, np.nan), np.full(2, np.nan), 0, image, first)
    centroid = np.array([grid @ marginal / total for grid, marginal in zip((x, y), marginals)])
    rms = np.sqrt([((grid - mean) ** 2) @ marginal / total
                   for grid, mean, marginal in zip((x, y), centroid, marginals)])
    return Spot(total, centroid, rms, float(image.max()), image, first)


def parallel_visibility(source_radius, opening_radius, distance):
    """Analytic circle-overlap reference for a distant camera."""
    if distance <= opening_radius - source_radius:
        return 1.0
    if distance >= source_radius + opening_radius:
        return 0.0
    r, R, d = source_radius, opening_radius, distance
    area = (r * r * math.acos((d * d + r * r - R * R) / (2 * d * r))
            + R * R * math.acos((d * d + R * R - r * r) / (2 * d * R))
            - math.sqrt((-d + r + R) * (d + r - R) * (d - r + R) * (d + r + R)) / 2)
    return area / (math.pi * r * r)


def run_case(args, scene, sources, pupil_offsets, focal_length_px, pupil_area, range_ft, angle_deg):
    angle = math.radians(angle_deg)
    distance = range_ft * FEET
    camera = distance * np.array([math.sin(angle), 0, math.cos(angle)])
    bare_power, recessed_power = trace_source(scene, sources, pupil_offsets, camera, pupil_area)
    points = project(sources, camera, focal_length_px)
    bare = measure_spot(points, bare_power, args.psf_sigma_px)
    recessed = measure_spot(points, recessed_power, args.psf_sigma_px)
    row = {
        "range_ft": range_ft,
        "view_angle_deg": angle_deg,
        "emitter_diameter_mm": args.emitter_diameter_mm,
        "opening_diameter_mm": args.opening_diameter_mm,
        "recess_mm": args.recess_mm,
        "f_number": args.f_number,
        "psf_sigma_px": args.psf_sigma_px,
        "emitter_samples": len(sources),
        "pupil_samples": len(pupil_offsets),
        "bare_pupil_power_fraction": float(bare_power.sum()),
        "recessed_pupil_power_fraction": float(recessed_power.sum()),
        "opening_transmission": float(recessed_power.sum() / bare_power.sum()),
        "parallel_overlap_reference": parallel_visibility(
            args.emitter_diameter_mm * MM / 2, args.opening_diameter_mm * MM / 2,
            args.recess_mm * MM * abs(math.tan(angle)),
        ),
        "bare_sensor_power_fraction": bare.power_fraction,
        "recessed_sensor_power_fraction": recessed.power_fraction,
        "bare_peak_pixel_power_fraction": bare.peak_fraction,
        "recessed_peak_pixel_power_fraction": recessed.peak_fraction,
        "centroid_shift_x_px": (
            float(recessed.centroid_xy[0] - bare.centroid_xy[0])
            if bare.power_fraction and recessed.power_fraction else None
        ),
        "bare_spot_rms_x_px": float(bare.rms_xy[0]),
        "recessed_spot_rms_x_px": float(recessed.rms_xy[0]),
    }
    emitter_center_px = project(np.zeros((1, 3)), camera, focal_length_px)[0]
    return row, sensor_crop(bare, emitter_center_px), sensor_crop(recessed, emitter_center_px)


def sensor_crop(spot, center_xy):
    """Return a 9 x 9 sensor crop aligned to the same reference for both spots."""
    center = np.floor(center_xy + 0.5).astype(int)
    local_x, local_y = center - spot.origin_xy
    x = np.arange(local_x - 4, local_x + 5)
    y = np.arange(local_y - 4, local_y + 5)
    valid_x = (0 <= x) & (x < spot.image.shape[1])
    valid_y = (0 <= y) & (y < spot.image.shape[0])
    crop = np.zeros((9, 9))
    crop[np.ix_(valid_y, valid_x)] = spot.image[np.ix_(y[valid_y], x[valid_x])]
    return crop


def write_preview(path, cases, args):
    """Draw the modeled sensor pixels using one linear brightness scale per range."""
    width, header_height, row_height = 876, 167, 130
    canvas = np.full((header_height + row_height * len(cases) + 28, width, 3), (244, 244, 240), np.uint8)
    ink, muted, accent = (37, 36, 29), (92, 89, 82), (110, 80, 30)

    def label(text, x, y, scale=0.52, color=ink, weight=1):
        cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, weight, cv2.LINE_AA)

    label("One LED on the sensor", 35, 49, 1.06, weight=2)
    label(
        f"{args.emitter_diameter_mm:g} mm emitter  /  {args.opening_diameter_mm:g} mm opening"
        f"  /  {args.recess_mm:g} mm recess",
        36, 78, 0.56, muted,
    )
    label("9 x 9 sensor-pixel crops. Pixel values share one linear scale per range.", 36, 106, 0.49, muted)
    for heading, x in (("Range / angle", 55), ("Bare LED", 245), ("Recessed LED", 429), ("Opening transmission", 625)):
        label(heading, x, 151, 0.53, accent, 2)

    peaks_by_range = {}
    for row, bare, _ in cases:
        distance = row["range_ft"]
        peaks_by_range[distance] = max(peaks_by_range.get(distance, 0), float(bare.max()))

    for idx, (row, bare, recessed) in enumerate(cases):
        y = header_height + idx * row_height
        cv2.rectangle(canvas, (33, y), (width - 34, y + row_height - 10), (255, 255, 255), -1)
        label(f"{row['range_ft']:g} ft", 55, y + 49, 0.73, weight=2)
        label(f"{row['view_angle_deg']:g} deg off-axis", 55, y + 78, 0.49, muted)
        peak = peaks_by_range[row["range_ft"]]
        for x, crop in ((245, bare), (429, recessed)):
            scale = 255 / peak if peak else 0
            gray = np.rint(crop * scale).clip(0, 255).astype(np.uint8)
            tile = cv2.resize(gray, (99, 99), interpolation=cv2.INTER_NEAREST)
            canvas[y + 10:y + 109, x:x + 99] = tile[:, :, None]
        label(f"{row['opening_transmission']:.2%}", 625, y + 49, 0.82, weight=2)
        shift = row["centroid_shift_x_px"]
        label(f"Horizontal shift {shift:+.3f} px" if shift is not None else "No centroid", 625, y + 78, 0.49, muted)

    ok, encoded = cv2.imencode(".png", canvas)
    if not ok:
        raise RuntimeError("Could not encode the sensor preview.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emitter-diameter-mm", type=float, default=2)
    parser.add_argument("--opening-diameter-mm", type=float, default=4)
    parser.add_argument("--recess-mm", type=float, default=2)
    parser.add_argument("--f-number", type=float, default=2.8)
    parser.add_argument("--psf-sigma-px", type=float, default=0.8)
    parser.add_argument("--ranges-ft", nargs="+", type=float, default=[3, 30])
    parser.add_argument("--angles-deg", nargs="+", type=float, default=[0, 16, 32])
    parser.add_argument("--source-rings", type=int, default=24)
    parser.add_argument("--output", type=Path, default=Path("results/one-led.csv"))
    parser.add_argument("--preview", type=Path, help="Save bare and recessed sensor crops as a PNG.")
    args = parser.parse_args()
    if args.preview and (args.preview.suffix.lower() != ".png" or args.preview.resolve() == args.output.resolve()):
        parser.error("The preview must be a PNG path separate from the CSV.")
    if args.preview and len(args.ranges_ft) * len(args.angles_deg) > 40:
        parser.error("The preview supports up to 40 range and angle pairs per image.")
    dimensions = (
        args.emitter_diameter_mm, args.opening_diameter_mm, args.recess_mm,
        args.f_number, *args.ranges_ft,
    )
    if any(not math.isfinite(value) or value <= 0 for value in dimensions):
        parser.error("Dimensions, f-number, and ranges must be finite and positive.")
    if args.opening_diameter_mm < args.emitter_diameter_mm:
        parser.error("The opening must fit the emitter for this straight-bore model.")
    if not math.isfinite(args.psf_sigma_px) or not 0.05 <= args.psf_sigma_px <= 8:
        parser.error("The PSF sigma must be between 0.05 and 8 px.")
    if any(not math.isfinite(angle) or abs(angle) >= 35 for angle in args.angles_deg):
        parser.error("The absolute view angle must be below the nominal 35-degree half field.")
    if not 1 <= args.source_rings <= 96:
        parser.error("The source-ring count must be between 1 and 96.")
    if min(args.ranges_ft) * FEET * math.cos(math.radians(max(map(abs, args.angles_deg)))) <= args.recess_mm * MM:
        parser.error("The camera must be in front of the opening.")

    mi.set_variant("scalar_spectral")
    dr.set_thread_count(4)
    scene = aperture_scene(args.opening_diameter_mm * MM / 2, args.recess_mm * MM, max(args.ranges_ft) * FEET)
    sources = disk_samples(args.emitter_diameter_mm * MM / 2, args.source_rings, azimuths=64)
    focal_length_px = (WIDTH / 2) / math.tan(math.radians(35))
    pupil_radius = focal_length_px * 3e-6 / (2 * args.f_number)
    pupil_offsets = disk_samples(pupil_radius, rings=2, azimuths=8)
    pupil_area = math.pi * pupil_radius**2
    cases = [
        run_case(args, scene, sources, pupil_offsets, focal_length_px, pupil_area, distance, angle)
        for distance in args.ranges_ft for angle in args.angles_deg
    ]
    rows = [row for row, _, _ in cases]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print("Range (ft)   View (deg)   Opening transmission   Centroid shift (px)")
    for row in rows:
        shift = row["centroid_shift_x_px"]
        shift_label = f"{shift:.4f}" if shift is not None else "n/a"
        print(f"{row['range_ft']:10.1f} {row['view_angle_deg']:12.1f} "
              f"{row['opening_transmission']:20.2%} {shift_label:>21}")
    print(f"CSV: {args.output.resolve()}")
    if args.preview:
        write_preview(args.preview, cases, args)
        print(f"Preview: {args.preview.resolve()}")


if __name__ == "__main__":
    main()

