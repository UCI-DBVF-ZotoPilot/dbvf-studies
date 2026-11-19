# LED constellation vs AprilTag for nadir payload pose (OV9281, 3-12 m, daylight)

Synthetic-first study, 2026-11-18. Everything here comes from a physically based simulation (radiometry,
optics, sensor noise, MJPEG, camera sway, real background plates). No flight or bench data yet.
All code is in this folder; every number can be regenerated (see "Reproduce" at the end).

## 1. Answer first

**Recommendation: pursue Option A, an active 940 nm LED constellation with a 940 nm bandpass filter on
the camera and a blink-code ID, with conditions (below). Optionally add a printed tag on the same lid
for the last metre and for an unpowered payload.**

What decides it is robustness, not accuracy. **Both options measure lateral position and yaw far better
than the target at every altitude.** The vision error is 10-100x smaller than the error from the rest of
the system (attitude, mount, calibration, timing). The difference is how often each one gives an
answer at all in real daylight:

| At 9.1 m (30 ft), 30x30 cm marker area | A: LED 940 nm + filter, 200 mW/sr | B: tag36h11 30 cm (pupil-apriltags) |
|---|---|---|
| Detection, grass / concrete / asphalt / real clip | 1.00 / 0.92 / 1.00 / 1.00 | 0.98 / 1.00 / **0.00** / 0.98 |
| ... asphalt with exposure metered on the tag | (not needed) | 1.00 |
| Sun glint on the marker | not affected (point sources) | **0.00** |
| 30 specular glints in the background | 1.00 | 0.65 (asphalt already 0) |
| Extra motion blur 4 px / 6 px | 1.00 / 0.95 | 0.40 / 0.02 |
| Optical blur σ 1.6 px (soft focus) | 0.62 | **0.00** |
| Lateral p95, bearing x known height (vision only) | 0.24 cm | 0.06 cm |
| Lateral p95, full PnP translation (no rangefinder) | 1.9 cm | 8.3 cm |
| Height: bias / p95 scatter | -1.6 cm / 8.6 cm | **+23 cm** / 16 cm |
| Yaw p95 | 0.83° | 0.74° |
| False detections per empty frame | 0.013 geometric, 0 after blink ID | 0 (tag36h11) |
| ID | 0.48 s code word; decoded in 83% of 1.2 s windows | every frame |
| Compute, this PC, one thread (1280x720) | 10-25 ms full frame | 50 ms (pupil), 27 ms (aruco) |

**Accuracy against the target (±2-5 cm lateral, ±2° yaw), whole system, calibrated (Section 6):**

- Lateral, 95% (2σ): **2.6 cm at 3 m, 5.2 cm at 6 m, 8.0 cm at 9.1 m, 10.5 cm at 12 m**, for either
  option. The 2σ error reaches ±2 cm at about 2.3 m and ±5 cm at about 5.7 m. At 9.1 m, ±5 cm needs
  roll/pitch attitude good to about 0.1° and the mount to about 0.05°. This is a system limit, the
  same for both markers, and it shrinks in proportion to height as the drone descends.
- Yaw, 95%: **about 1.1°**, for either option at any altitude. Meets ±2°.
- Uncalibrated (nominal intrinsics, bracket as built, no time-offset correction): 43 cm (2σ) at
  9.1 m. **Calibration is not optional.**

### Conditions on the recommendation

1. **Emitters:** five 940 nm LEDs of about **200 mW/sr each** toward the camera (1 W-class IR LEDs,
   pulsed at the 50% blink duty). At 5 mW/sr, pose still works to 9 m (0.96) but ID decoding falls
   to 58% per 1.2 s at 9.1 m and 42% at 12 m.
2. **Filter:** a 940 nm bandpass (about 50 nm wide) on the lens. The OV9281 has no IR-cut filter, so
   this works. Without a filter, red LEDs need the same 200 mW/sr and **fail completely with 30
   background glints** (0.17), because a glint looks like an LED in a single frame.
3. **Focus the lens at 940 nm.** A soft spot (σ ≥ 1.6 px) costs the filtered LED 40% of detections.
   M12 lenses focused in visible light shift focus at 940 nm.
4. **Lateral = bearing of the constellation centre x height from a rangefinder** (what ArduPilot's
   `LANDING_TARGET` takes). The full PnP solution is 8x worse at 9 m because of the plane's two-fold
   tilt ambiguity.
5. **Calibrate:** intrinsics (checkerboard), camera-to-IMU rotation (against RTK or a level
   reference) and camera-to-IMU time offset (UVC gives only host arrival time).
6. **On the Orin Nano, track a region of interest** after the first lock. Full-frame processing at
   100 FPS doesn't fit on the CPU (Section 7).
7. **Gate on the blink ID** before trusting a pose: the geometric check alone accepts about 1 false
   constellation per 80 empty frames on asphalt.

### When to choose the tag instead (Option B)

If the payload cannot carry power or a blinking circuit, use **tag36h11, 30 cm or larger, with
pupil-apriltags, hamming 0 only, exposure metered on the tag, a matte laminate and a sharp lens**.
Under those conditions it detected in 100% of trials on grass, concrete and asphalt at 9.1 m, and
gives the best bearing of all. But it **fails outright** under a sun glint on the tag, with soft focus
(σ ≥ 1.6 px) or with motion blur ≥ 6 px, and a 30 cm tag is near its resolution limit at 12 m
(2.3 px per cell, measured minimum 2.0). Its height estimate is biased by +2.5-4% from white bloom,
so it needs a rangefinder too. **Do not use tag16h5:** even with hamming 0 it produced a false ID in
1-4% of frames.

### Hybrid

A tag printed on the lid between the LEDs costs nothing. It gives a passive fallback and the
sub-millimetre bearing of the tag at low altitude. Laser toner is carbon black, which also absorbs at
940 nm, so the tag *should* still be visible through the 940 nm filter. That was not simulated: the
bench test below checks it.

## 2. Setup and assumptions

| Item | Value | Status |
|---|---|---|
| Sensor | OV9281 (Arducam B0332), mono, global shutter, 3 µm pixels, no IR-cut | given |
| Modes | 1280x800 and 1280x720 at 100 FPS, MJPEG over UVC | given |
| Lens | 70° HFOV → fx = 914 px; f/2.8 | given (nominal; real lenses vary ±3%) |
| Read noise / gain | 2.5 e⁻ / 6.5 e⁻ per 10-bit DN, full well = 1023 DN | given (6-7 e⁻/DN) |
| PSF | Gaussian, σ = 0.8 px (sharp M12 at f/2.8) | **assumed**; 0.5-2.0 swept |
| MJPEG quality | 80 (firmware quality unknown) | **assumed**; 95-20 swept |
| Auto-exposure | sunlit ground at 30% of full scale | **assumed**; 10% swept ("tag-metered") |
| Camera sway | 10 °/s 1σ per axis, AR(1) in blink sequences | **assumed** |
| Payload | 40 cm lid, tilt ≤ 10°, centre within 40% of the field | **assumed** |
| LED layout | 5 LEDs inside 30x30 cm (Section 3.5) | design |
| LED intensity | 5 and 200 mW/sr at 630, 660 and 940 nm, Lambertian within view | design sweep |
| Filters | none; 660 nm and 940 nm bandpass, 50 nm FWHM | design sweep |
| Spectra, QE, sun | copied from the beacon link-budget model | reused |
| Tag | laser toner ρ 0.05 on paper ρ 0.85, grey lid ρ 0.25 | **assumed** |
| Grounds | procedural grass, concrete, asphalt; plates from a real 1280x720 daytime clip | |
| Trials | 80 random poses per option x altitude cell (20 per ground) | binomial 95% CI ≈ ±0.06 at p = 0.8 |

Altitudes: 3, 4.5, 6, 7.5, **9.144 (30 ft)**, 10.5 and 12 m.

## 3. How it works (enough to rebuild it)

### 3.1 Pinhole camera

A camera-frame point (X, Y, Z), with x right, y down and z along the optical axis toward the
ground, lands on pixel

    u = fx * X / Z + cx        v = fy * Y / Z + cy

or, in matrix form, `s [u v 1]^T = K [R | t] [X_w Y_w Z_w 1]^T` with
`K = [[fx, 0, cx], [0, fy, cy], [0, 0, 1]]`. `(R, t)` is the payload's pose in the camera frame:
a point P on the payload (metres, payload frame) sits at `R P + t`.

- `fx = (W/2) / tan(HFOV/2)` = 640 / tan(35°) = **914 px** for 1280 px and 70°.
- One pixel covers `h / fx` on the ground: **1.0 cm at 9.1 m**, 0.33 cm at 3 m, 1.3 cm at 12 m.
- A 30 cm feature at 9.1 m spans `0.30 * 914 / 9.144` = **30 px**.
- **Error scaling.** A centroid error of σ px is an angle error of σ/fx rad, so a lateral error
  of `h σ / fx` (0.1 px → 1 mm at 9.1 m). Height comes from apparent size: with baseline b px,
  `σ_h / h ≈ σ / b`, so height error grows as h². Yaw comes from the direction of a baseline:
  `σ_yaw ≈ σ / b` rad, so it grows as h.

**The payload is flat, so the mapping from payload plane to image is a homography.** For points
with Z = 0 in the payload frame, `[u v 1]^T ~ K [r1 r2 t] [X Y 1]^T` (r1, r2 are the first two
columns of R). The renderer warps the lid texture with this 3x3 matrix.

### 3.2 Sub-pixel centroiding (LEDs)

A small light source is spread by the lens over a few pixels (the point-spread function, PSF).
Its position is the **intensity-weighted mean** of the pixel coordinates:

    x_c = Σ w_i x_i / Σ w_i,     y_c = Σ w_i y_i / Σ w_i,     w_i = max(I_i − b, 0)

- `I_i` is the pixel value in a small window around the blob. In the ON−OFF difference image the
  background has already cancelled.
- `b` is the local background, the median of the window border. Subtracting it stops the noise
  floor from pulling the estimate toward the window centre.
- With a symmetric PSF this is unbiased. Its noise is roughly
  `σ_PSF / SNR`: a blob 2 px wide at SNR 100 gives about 0.02 px.
- **Saturation.** A clipped blob is still symmetric, so its centroid stays unbiased, but its
  flux no longer tells you its brightness.
- **JPEG** blocks (8x8) add small biases. The simulation includes them.

### 3.3 Corners (AprilTags)

The AprilTag detector segments black/white regions, fits straight lines to the four edges of
the black square and intersects them. A line fit uses tens of edge pixels, so corners are good
to a fraction of a pixel when the edges are sharp and 3 px or more long. The payload's centre is
the intersection of the diagonals, so its *bearing* is very accurate. Its *size* (and so height)
depends on where the edge is judged to be. An overexposed white bleeds over the black and
shrinks the square: a systematic height bias, seen in the results.

### 3.4 Pose from 4+ coplanar points: PnP with IPPE

The detectors give n ≥ 4 image points `p_i` whose payload-frame positions `P_i` (all with Z = 0)
are known. PnP ("Perspective-n-Point") finds the `(R, t)` that minimises the reprojection error
`Σ ‖p_i − π(K (R P_i + t))‖²`.

**IPPE** (Infinitesimal Plane-based Pose Estimation, Collins & Bartoli 2014), `cv2.SOLVEPNP_IPPE`:

1. Fit the homography H from payload plane to normalised image coordinates (apply K⁻¹ first).
2. A homography's local derivative (its 2x2 Jacobian) at one point fixes the plane's rotation up
   to a **two-fold ambiguity**: the plane tilted "toward" or "away" by the same angle looks almost
   the same when the view is near-frontal.
3. IPPE returns both rotations, each with its best t. OpenCV refines them with Levenberg-Marquardt.
   We keep the one with the lower reprojection error.

**What this means for a nadir drone camera.** Looking straight down at a small marker, the two
solutions differ mostly in **tilt** and slightly in yaw; the centre's bearing hardly changes. In
this study:

- lateral position is read as the **bearing** of the marker centre (ray `t/|t_z|`) times a known
  height (rangefinder / RTK / baro). That is what ArduPilot's `LANDING_TARGET` (angle_x, angle_y
  + distance) consumes.
- yaw is read **without PnP**: normalise the image points (apply K⁻¹), then fit a 2-D similarity
  from the layout to them (the same complex-number fit as in 3.5). The rotation angle of that fit
  is the yaw. A wrong tilt branch cannot disturb it. Its floor (about 0.85° p95) is the projection
  of a payload tilted by up to 10° and seen off-axis. The heading from the PnP rotation is better
  close up (0.1° at 3 m), but from about 6 m it picks the wrong tilt branch often enough to reach
  3° p95 (measured, Section 4.2).
- tilt is not used. It needs a larger marker or a known ground plane.

`SOLVEPNP_IPPE_SQUARE` is the same idea for the 4 corners of a square, in a fixed corner order.

### 3.5 Labelling the constellation

The LEDs are identical points, so the detector must work out which blob is which LED. The layout
(metres, centre = 0):

    A (-0.14,-0.14)   B (0.14,-0.14)   C (0.14,0.14)   D (-0.14,0.05)   E (-0.03,0.14)

Three LEDs sit on corners (longest baselines). D and E are pulled off the fourth corner so no
rotation or relabelling maps the pattern onto itself.

- Looking down, with tilt ≤ 10°, the image of the layout is close to a **2-D similarity**
  (rotation + scale + shift).
- Try every subset of 5 (or 4) of the brightest blobs and every assignment of them to layout
  points (5! = 120). For each, fit the best similarity in closed form, treating 2-D points as
  complex numbers: with centred points a (layout) and b (image), `z = Σ conj(a)·b / Σ|a|²`
  (`z = s·e^{iθ}`). The residual is `b − z·a`.
- Keep the assignment with the smallest residual relative to the pattern size, if it is below 5%.
- **Design check:** the smallest residual of any *wrong* labelling of this layout is
  **0.31** (all five visible) and **0.18** (any four). A 10° tilt distorts the pattern by about
  1%, so the right labelling wins by a wide margin. A square has margin 0 (90° symmetry).

### 3.6 Blink code (identity)

All LEDs blink together; the code word carries the payload ID.

- **Slot:** 2 camera frames (20 ms). LED and camera clocks are not synchronised. The exposure is
  short (0.03-4 ms), so a frame sees the LED either on or off, except rarely at an edge.
- **Manchester coding:** bit 1 = [ON, OFF], bit 0 = [OFF, ON]. Every bit has one ON and one OFF
  slot, so the LEDs are lit half the time and a fresh ON/OFF pair for differencing is never more
  than 2 slots away.
- **Word:** sync `ON ON ON OFF OFF OFF` (three equal slots never occur in Manchester data), then 8
  ID bits and 1 even-parity bit: 24 slots = 48 frames = **0.48 s**. 256 IDs.
- **Decoder:**
  1. For each consecutive frame pair, look for the constellation in (new − old) and (old − new),
     and check the LEDs really are dark in the "off" frame. A hit says "turned on" or "turned
     off" at that frame.
  2. Hold the state between transitions; turn run lengths into slots: `round(frames / 2)`.
  3. Find the sync pattern, read the Manchester pairs, check parity.
- Pose is available at every transition (25-50 Hz). ID needs one full word after the first sync
  (≤ 0.96 s), then only re-confirmation.
- **Why not just threshold one frame?** With no filter in daylight, an LED is fainter than many
  sunlit details, so only the ON−OFF difference separates it. Behind a narrow bandpass filter
  with a 1 W emitter, a single-frame threshold works too (measured below). The code still
  provides the ID and rejects glints.

### 3.7 Renderer (what is simulated)

- **Scene:** linear signal in 10-bit DN. Auto-exposure puts sunlit ground at 30% of full scale.
  Any surface of reflectance ρ is `ρ / ρ_ground × that level`, so a white tag on dark asphalt
  overexposes, as it would.
- **Backgrounds:** procedural grass, concrete (stains, cracks, joints) and asphalt (aggregate, a
  painted stripe), plus grass plates from the real 1280x720 daytime clip.
- **Payload:** a 40 cm lid. AprilTag: laser-toner black (ρ 0.05) on paper (ρ 0.85) on a grey lid
  (ρ 0.25). LEDs: on a matte-black lid. A grey lid saturates under a 660 nm filter over grass,
  burying the LEDs.
- **Edges:** the payload's bounding box is rendered 2-8x finer and area-averaged (pixel
  integration).
- **LEDs:** point sources; total flux = `C / η × ground level` from the link budget (C =
  brightest-pixel contrast, η = 0.4), falling as 1/h².
- **Optics:** Gaussian PSF σ = 0.8 px; motion blur = a line of length `fx · |ω| · t_exp` (ω drawn
  per frame, 10 °/s 1-σ per axis), plus an "extra blur" stress factor.
- **Sensor:** Poisson shot noise (6.5 e⁻/DN), 2.5 e⁻ read noise, 10-bit clip, 8-bit output,
  **MJPEG** at quality 80 (stress 95-20).
- **Between frames:** the camera rotates by ω × 10 ms. The background and payload are re-rendered
  with that rotation, so differencing sees real misregistration. The LED detector removes the
  global shift with phase correlation (the gyro could do this in flight).
- **Glints:** 0-30 tiny specular spots up to 20× ground (half static, half flickering), and an
  optional saturating sun glint on the tag.
- **Exposure time** from radiometry: 0.03-0.1 ms without a filter, 0.9-4 ms behind a 50 nm
  bandpass. Motion blur is negligible except under the stress factor.

## 4. Results

The full tables, every option x altitude x factor, are in [results/tables.md](results/tables.md).
Raw per-trial rows are in `results/*.csv`. Options compared:

- **A (LED):** 940 nm + 940 bandpass at 200 and 5 mW/sr (ON−OFF difference); 940 nm + filter with a
  single-frame threshold; 660 nm + 660 bandpass at 200 mW/sr; red 630 nm with no filter at 200 and
  5 mW/sr.
- **B (tag), 30 cm including the quiet zone:** tag36h11, tag25h9 and tag16h5 with pupil-apriltags;
  tag36h11 and tag16h5 with OpenCV aruco. Only hamming-0 decodes are accepted.

### 4.1 Detection rate

![detection vs altitude](figs/fig1_detection_vs_altitude.png)

| Option | grass | concrete | asphalt | real clip | (9.1-12 m only) |
|---|---|---|---|---|---|
| LED 940 nm + filter, 200 mW/sr | 1.00 | 0.92 | 1.00 | 1.00 | |
| LED 940 nm + filter, single frame | 1.00 | 1.00 | 1.00 | 1.00 | |
| LED 940 nm + filter, 5 mW/sr | 1.00 | 1.00 | 1.00 | 0.77 | |
| LED 660 nm + filter, 200 mW/sr | 1.00 | 1.00 | 1.00 | 1.00 | |
| LED red, no filter, 200 mW/sr | 1.00 | 1.00 | 1.00 | 1.00 | |
| LED red, no filter, 5 mW/sr | 0.00 | 0.02 | 0.23 | 0.00 | |
| tag36h11 (pupil) | 0.98 | 1.00 | **0.00** | 0.98 | |
| tag25h9 (pupil) | 0.98 | 1.00 | **0.00** | 1.00 | |
| tag16h5 (pupil) | 1.00 | 1.00 | 0.30 | 1.00 | |
| tag36h11 (OpenCV aruco) | 0.50 | 0.95 | 0.00 | 0.58 | |

- **Why tags fail on asphalt.** Auto-exposure sets dark asphalt (ρ ≈ 0.08) to 30% of full scale, so
  white paper (ρ 0.85) is 10x brighter and clips. The bloom spreads over the black cells, which are
  2-3 px wide at 9 m. Below about 7.5 m the cells are wide enough to survive. **Metering on the tag**
  (ground at 10% of full scale) restores 1.00 on all grounds at 9.1 m (Section 4.3).
- pupil-apriltags beats OpenCV aruco at range for tag36h11 (aruco loses it from 6 m).
- 5 mW/sr without a filter is not viable beyond about 4.5 m in daylight.

### 4.2 Lateral, height and yaw error

![errors vs altitude](figs/fig2_errors_vs_altitude.png)

p95 errors over the detected trials (all grounds pooled):

| Option | 3 m | 6 m | 9.1 m | 12 m |
|---|---|---|---|---|
| **Lateral, bearing x known height (cm)** | | | | |
| LED 940 + filter, 200 mW/sr | 0.04 | 0.15 | 0.24 | 0.33 |
| LED red, no filter, 200 mW/sr | 0.05 | 0.11 | 0.18 | 0.23 |
| tag36h11 (pupil) | 0.02 | 0.05 | 0.06 | 0.10 |
| **Lateral, full PnP translation (cm)** | | | | |
| LED 940 + filter, 200 mW/sr | 0.1 | 0.5 | 1.9 | 2.5 |
| tag36h11 (pupil) | 1.9 | 8.8 | 8.3 | 13.1 |
| **Height bias / p95 scatter (cm)** | | | | |
| LED 940 + filter, 200 mW/sr | -0.1 / 0.6 | -0.2 / 3.3 | -1.6 / 8.6 | -3.2 / 12.7 |
| tag36h11 (pupil) | +4.0 / 5.0 | +16.2 / 20.4 | +23.1 / 16.4 | +39.8 / 19.8 |
| **Yaw, 2-D similarity (deg)** | | | | |
| LED 940 + filter, 200 mW/sr | 0.86 | 0.85 | 0.83 | 1.08 |
| tag36h11 (pupil) | 0.85 | 0.89 | 0.74 | 0.97 |
| **Yaw, from the PnP rotation (deg)** | | | | |
| LED 940 + filter, 200 mW/sr | 0.11 | 1.83 | 2.88 | 2.77 |
| tag36h11 (pupil) | 0.13 | 0.39 | 2.67 | 3.47 |

![height error](figs/fig3_height_error.png)

What the numbers mean:

- **Lateral (bearing).** Both options are an order of magnitude below the target at every height. The
  tag's corners come from line fits over many edge pixels, so its centre is about 3-4x steadier than
  an LED centroid. Neither number matters next to the system terms (Section 6).
- **Lateral (full PnP).** Without a rangefinder, height comes from apparent size, and its error leaks
  into lateral. LED: ≤ 2 cm to 9 m. Tag: 2-13 cm, because of the bloom bias.
- **Height.** LED height is unbiased, with scatter growing as h² (8.6 cm p95 at 9.1 m). The tag reads
  2.5-4% too far, because the clipped white shrinks the black square. A rangefinder fixes both.
- **Yaw.** The 2-D similarity estimate is flat at about 0.85° p95 for both options. That floor is
  not pixel noise: it is how a tilted payload (≤ 10°) seen off-axis projects its heading into the
  image. It meets ±2° everywhere. The PnP rotation is better at 3 m (0.1°) but inherits IPPE's tilt
  ambiguity from about 6 m (Section 3.4). In practice: use the PnP yaw when its two IPPE branches
  agree or below about 4.5 m, otherwise the similarity yaw.

### 4.3 Stress at 9.1 m (one factor at a time; grass, concrete and asphalt pooled)

![stress](figs/fig4_stress_9m.png)

| Factor | LED 940 + filter | LED red, no filter | tag36h11 | tag16h5 |
|---|---|---|---|---|
| Baseline (Q80, σ 0.8) | 0.98 | 1.00 | 0.67 (asphalt 0) | 0.85 |
| MJPEG Q40 / Q20 | 1.00 / 0.78 | 1.00 / 0.77 | 0.67 / 0.67 | 0.82 / 0.80 |
| Extra motion blur 4 px / 6 px | 1.00 / 0.95 | 1.00 / 1.00 | 0.40 / 0.02 | 0.67 / 0.40 |
| Optical blur σ 1.2 / 1.6 / 2.0 px | 1.00 / 0.62 / 0.33 | 1.00 / 1.00 / 1.00 | 0.65 / 0.00 / 0.00 | 0.67 / 0.67 / 0.00 |
| 30 background glints | **1.00** | **0.17** | 0.65 | 0.93 |
| Sun glint on the tag | n/a | n/a | **0.00** | **0.00** |
| Exposure metered on the tag | n/a | n/a | **1.00** | **1.00** |

- **The tag needs sharp images.** A 30 cm tag36h11 at 9 m has 3 px cells. Motion blur over about 4 px
  or a soft lens (σ ≥ 1.6 px) erases the code. The 70° lens at 100 FPS keeps motion blur small only
  if exposure stays short (0.03-0.1 ms unfiltered; 0.9-4 ms behind a 50 nm filter).
- **The filtered LED weakens with soft focus** (0.62 at σ 1.6): with a narrow filter the blob is spread
  over more pixels at a modest peak, and the shape filter starts rejecting it. Focus at 940 nm.
- **Glints** are the unfiltered LED's failure mode. A single-frame bright spot is indistinguishable
  from an LED, and the brute-force labelling then finds a wrong constellation or none. The filter
  removes about 95% of the sunlight, and the glints with it.
- **Exposure is a design choice for tags.** Metering on the tag (ground at 10% of full scale) fixes
  asphalt with no loss on grass or concrete.

### 4.4 Tag size

![tag size](figs/fig5_tag_size.png)

Detection needs **at least 2.0 px per cell** (tag36h11) or 2.2 px (tag25h9, tag16h5). With the cell
equal to size / (bits + 4) and pixels per metre equal to fx / h:

| Family | Cells across (incl. quiet zone) | Smallest size for 12 m | ... for 9.1 m |
|---|---|---|---|
| tag36h11 | 10 | 26 cm | 20 cm |
| tag25h9 | 9 | 26 cm | 20 cm |
| tag16h5 | 8 | 23 cm | 18 cm |

30 cm meets 12 m with little margin. Within the 30x30 cm area, tag36h11 is the right family: tag16h5
is smaller but gives false IDs, and tag25h9 gains nothing.

### 4.5 Averaging N frames

![averaging](figs/fig6_averaging.png)

**Averaging a static payload over 5-25 frames does not help** (lateral 0.15 → 0.12 cm for the LED;
yaw changes are sampling noise between pose sets). Per-frame noise is already small. What remains is
a per-pose bias (centroid and JPEG bias, projected tilt), which averaging can't remove. The same is
true of the system terms in Section 6. Averaging is still worth doing in the flight filter to reject
outliers.

### 4.6 False detections (no payload; 30 glints per frame; 80 frames per ground)

| Detector | False per frame, raw | After filter |
|---|---|---|
| tag36h11 (pupil or aruco) | 0 | 0 |
| tag25h9 (pupil) | 0-0.04 | 0 |
| **tag16h5 (pupil)** | **0.8-11.6** | **0.013-0.037** (hamming 0) |
| tag16h5 / tag25h9 (aruco) | 0 | 0 |
| LED geometric constellation (single pair) | | 0-0.013 |
| LED with blink ID (48 empty 1.2 s sequences) | | **0 IDs** |

### 4.7 Blink-code ID (1.2 s sequences, 10 glints, camera sway, ±50 ppm LED clock, random phase)

| LED | 3 m | 6 m | 9.1 m | 12 m | Wrong IDs |
|---|---|---|---|---|---|
| 940 nm + filter, 200 mW/sr | 0.92 | 1.00 | 0.83 | 0.75 | 0 |
| 940 nm + filter, 5 mW/sr | 0.92 | 0.83 | 0.58 | 0.42 | 0 |
| red, no filter, 200 mW/sr | 1.00 | 0.92 | 0.92 | 0.92 | 0 |
| red, no filter, 5 mW/sr | 0.42 | 0 | 0 | 0 | 0 |

- The rate is the share of 1.2 s windows (2.5 words) that contain one complete, parity-correct word.
  Failures are missed transitions (a frame straddling an LED edge, or a sway frame), which break a
  word. They never produce a wrong ID.
- Over 3 s the chance of at least one good word is about 97% or better for the 200 mW/sr options, if windows
  are independent. Once the ID is known, a tracked pose only needs it re-confirmed.
- **Improvement for later (not done):** decode softly, using the expected Manchester timing to fill
  one missed transition, instead of requiring every slot.

## 5. Why lateral accuracy is a system problem, not a marker problem

A line-of-sight angle error δ moves the computed target on the ground by `h · δ`. At 9.1 m:

- 0.1° of attitude, mount or timing error = **1.6 cm**;
- 0.1 px of centroid error = 0.1 / 914 rad = **0.1 cm**.

So a 0.2° EKF attitude error alone (3.2 cm) outweighs both markers' vision error by 10-100x. Both
markers deliver about 0.1 cm (1σ); the budget below uses a conservative 0.3 cm.

## 6. System error budget

Generated by `python -m experiments.error_budget`. Every input is an **assumption** stated in that
file. Angle terms scale with h.

#### Lateral error budget, calibrated system (cm, 1σ)

| Term (1σ) | 3 m | 6 m | 9.144 m | 12 m | Note |
|---|---|---|---|---|---|
| Vision (this study, scaled by h) | 0.10 | 0.20 | 0.30 | 0.39 | conservative; simulation gives ~0.1 at 9.1 m |
| Camera-IMU time offset after calibration (3 ms jitter x 10 °/s) | 0.16 | 0.31 | 0.48 | 0.63 | UVC gives host arrival time only; constant latency calibrated out |
| Mount misalignment after calibration (0.1°) | 0.52 | 1.05 | 1.60 | 2.09 | calibrated against RTK or a level reference |
| Mount flex / vibration (0.05°) | 0.26 | 0.52 | 0.80 | 1.05 | rigid bracket, no gimbal |
| **EKF attitude error (0.2° roll/pitch)** | **1.05** | **2.09** | **3.19** | **4.19** | typical EKF3 level accuracy in hover |
| Principal point residual (0.5 px) | 0.16 | 0.33 | 0.50 | 0.66 | after a checkerboard calibration |
| Distortion residual (0.2 px) | 0.07 | 0.13 | 0.20 | 0.26 | after calibration |
| Focal length error (0.5%) | 0.45 | 0.90 | 1.37 | 1.80 | scales the measured offset (offset = 0.3 h assumed) |
| **Root-sum-square** | **1.31** | **2.61** | **3.98** | **5.23** | |
| **~95% (2σ)** | **2.61** | **5.23** | **7.97** | **10.45** | |

#### Lateral error budget, uncalibrated system (cm, 1σ)

| Term (1σ) | 3 m | 6 m | 9.144 m | 12 m |
|---|---|---|---|---|
| Vision | 0.10 | 0.20 | 0.30 | 0.39 |
| Camera-IMU time offset ignored (20 ms) | 1.05 | 2.09 | 3.19 | 4.19 |
| Mount misalignment as built (1°) | 5.24 | 10.47 | 15.96 | 20.94 |
| Mount flex / vibration (0.05°) | 0.26 | 0.52 | 0.80 | 1.05 |
| EKF attitude error (0.2°) | 1.05 | 2.09 | 3.19 | 4.19 |
| Principal point at nominal centre (10 px) | 3.28 | 6.56 | 10.00 | 13.13 |
| Distortion uncorrected (5 px at 0.3 of the field) | 1.64 | 3.28 | 5.00 | 6.56 |
| Focal length nominal (3%) | 2.70 | 5.40 | 8.23 | 10.80 |
| **Root-sum-square** | **7.10** | **14.20** | **21.65** | **28.41** |
| **~95% (2σ)** | **14.20** | **28.41** | **43.30** | **56.82** |

#### Yaw error budget (deg, 1σ, independent of altitude)

| Term | deg |
|---|---|
| Vision yaw (simulation p95 0.85° ≈ 0.45° 1σ; 0.5° used) | 0.50 |
| Camera mount yaw after calibration | 0.20 |
| Camera-IMU time offset x yaw rate (3 ms x 10 °/s) | 0.03 |
| **RSS** | **0.54** |
| **~95%** | **1.08** |

**Reading the budget:**

- **±2 cm (95%)** holds up to about 2.3 m. **±5 cm** holds up to about 5.7 m.
- At 9.1 m, **±5 cm (95%)** needs EKF attitude 0.1°, mount 0.05° and focal length 0.25%. That gives
  1σ ≈ 2.3 cm. It is feasible with a good IMU and a careful calibration, but it is not the default.
- The largest single term is EKF attitude. The second is the mount.
- **Yaw ±2° holds with margin** at every altitude.

## 7. Compute: this PC and a Jetson Orin Nano estimate

Measured on this PC (Intel Core Ultra 9 285HX), **one thread**, median per frame:

| Step | 1280x720 | 1280x800 |
|---|---|---|
| MJPEG decode (libjpeg-turbo) | 1.7 ms | 1.8-1.9 ms |
| tag36h11, pupil, decimate 1 | 50-53 ms | 51-57 ms |
| tag36h11, pupil, decimate 2 | 20-22 ms (**misses at 9.1 m**) | 23 ms (misses) |
| tag36h11, OpenCV aruco | 27 ms | 30-33 ms (missed at 9.1 m) |
| LED, single-frame threshold (filtered) | 9.6-9.8 ms | 10.6 ms |
| LED, ON−OFF difference | 14-15 ms | 17 ms |
| LED, blink transition (both signs) | 24-25 ms | 27-28 ms |
| ... of which phase-correlation registration | 2.5-2.9 ms | 3.5-3.7 ms |
| solvePnP IPPE | 0.03 ms | 0.03 ms |

**Orin Nano estimate: 4-6x slower per thread** (6x Cortex-A78AE at 1.5-1.7 GHz against a desktop
core at up to 5.4 GHz; the OpenCV NEON paths are less wide than AVX2). **This is an estimate, not
measured.**

| Step (1280x720) | Orin Nano, 1 core | Fits 100 FPS (10 ms)? |
|---|---|---|
| MJPEG decode | 7-10 ms (CPU) | one core, just; check whether NVJPG hardware decode is available through the UVC path |
| LED single-frame, full frame | 40-60 ms | no: use for acquisition at 15-25 Hz |
| LED transition, full frame | 100-150 ms | no |
| **LED transition in a 160x160 ROI** (1/36 of the pixels) | **≈ 3-5 ms** | **yes** |
| tag36h11 pupil, full frame | 200-300 ms (≈ 60-90 ms on 4 threads) | no: about 10 Hz on 4 cores |
| tag36h11 pupil, in an ROI around the last tag | ≈ 10-20 ms | about 50-100 Hz |

**Architecture for either option:** full-frame acquisition at a low rate, then ROI tracking at
frame rate. The LED's per-frame work is simpler (threshold, components, centroid) and maps directly
to CUDA or VPI if needed. pupil-apriltags is CPU-only.

## 8. Cheapest bench test (do not buy yet: list only)

**Goal:** check the three simulation assumptions that decide the recommendation:

1. LED centroid jitter and detection in real sunlight through the 940 nm filter;
2. blink-ID decode rate with an unsynchronised LED clock;
3. the tag's failure modes (asphalt bloom, glint, blur) and whether a toner tag is still visible at
   940 nm.

**Setup (no drone, no Jetson, about half a day):**

- **A. Horizontal range.** The camera on a tripod looks horizontally at the target on a stand, in full
  sun, at 3, 6, 9.1 and 12 m (a tape or laser measure). The target faces the camera, with sun on its
  face. Use a sheet of asphalt-coloured board, or real pavement, as the background behind it.
- **B. Nadir shot.** From a balcony or upper window (6-9 m), with the camera on a pole arm looking
  straight down at the target on grass and on pavement. This gives the real background statistics
  and the true sun geometry.

Record 30 s per condition at 1280x720, 100 FPS, MJPEG, with the existing ProtoCam/UVC capture on the
PC. Run the detectors in this repo on the recordings.

| Part | Purpose | Approx. cost |
|---|---|---|
| Arducam B0332 OV9281 UVC camera (if not already on hand) | the flight camera | ≈ $40-60 |
| 940 nm bandpass filter, about 50 nm FWHM, sized for the lens (M12 thread-in or 12.5 mm disc) | daylight rejection | ≈ $15-30 |
| 5x 940 nm high-power IR LEDs on star boards (1 W-class, wide beam, about 200 mW/sr at 1 A) | the constellation | ≈ $20-40 |
| Constant-current driver (5 low-side MOSFETs + sense resistors, or a 1 A buck LED driver) | pulse the LEDs | ≈ $10 |
| Microcontroller (RP2040 Pico or similar) | generate the blink code (2 slots = 20 ms) | ≈ $5 |
| 2S LiPo or a 7.4 V pack, wiring, heat sinks or an aluminium plate | power and heat at 50% duty | ≈ $15 |
| 40x40 cm matte-black foam board or ABS, with LEDs drilled at the layout positions | the lid | ≈ $5 |
| tag36h11 printed 30 cm on matte paper with a laser printer; one copy laminated gloss, one matte | tag and glint test | ≈ $2 |
| 9x6 checkerboard (printed) | intrinsics calibration | ≈ $2 |
| Turntable or a protractor sheet under the target | yaw truth (±0.5°) | ≈ $0-10 |
| Tripod, tape measure or laser rangefinder | geometry truth | on hand |

**Total ≈ $75-180**, excluding the camera if already owned.

**IR eye safety:** 940 nm is invisible. Five 1 W emitters at close range can exceed the exposure
limits. Don't look into them at short range. Check the LED datasheet's IEC 62471 class.

**Pass criteria (from the simulation):**

- LED 940 + filter: detection ≥ 95% at 9.1 m in sun on both backgrounds; centroid jitter ≤ 0.1 px
  1σ; blink ID ≥ 80% per 1.2 s window; 0 wrong IDs.
- Tag: detected on pavement only with tag-metered exposure; 0% with the glossy laminate when it
  catches the sun; height bias +2-4%.
- Hybrid: tag decodable through the 940 nm filter (toner absorbs IR).
- Yaw against the turntable: p95 ≤ 1°.

If the LED misses these by a wide margin (for example jitter over 0.3 px or detection under 80%),
reconsider: the sweeps say the tag with tag-metered exposure is the fallback.

## 9. Limits of this study

- **Synthetic only.** The sensor, optics and backgrounds are modelled. Real lens aberrations
  (especially at 940 nm), flare, dust, and LED beam patterns that are not ideal are not.
- Lens distortion is not simulated: it is assumed calibrated out (it is in the error budget).
- Payload flat, tilt ≤ 10°, centre within 40% of the field. A swinging payload with more tilt helps
  PnP (less ambiguity) but stretches the 2-D similarity model used for labelling and yaw.
- One tag-metered exposure level was tested, at 9.1 m only. The tag's height bias with that exposure
  was not separated out.
- The Orin Nano numbers are an estimate. Nothing was run on a Jetson.
- 80 trials per main cell (20 per ground); detection rates carry about ±0.05-0.1 (95%) at mid
  values. Blink: 12 sequences per cell.
- The real-clip background is grass from one daytime recording.
- No GPU was used in this study.

## 10. Reproduce

```powershell
cd %USERPROFILE%\projects\dbvf_marker_compare
.venv\Scripts\python -I experiments\extract_backgrounds.py   # real background plates -> %TEMP%\marker-work\bg
.venv\Scripts\python -m experiments.sweep main stress size false avg --trials 20 --procs 6
.venv\Scripts\python -m experiments.blink --seqs 3 --procs 6
.venv\Scripts\python -m experiments.timing
.venv\Scripts\python -m experiments.error_budget
.venv\Scripts\python -m experiments.analyze                    # figs/ and results/tables.md
```

Run time on this PC with 6 workers: main, stress, size and avg take a few minutes each. The
false-positive sweep took 77 min on this run, because pupil tag16h5 decodes hundreds of candidates
per frame.

| File | What it does |
|---|---|
| `mc/camera.py` | camera model, PSF, motion blur, sensor noise, MJPEG |
| `mc/radiometry.py` | sun, ground, filter and LED radiometry (from the beacon link budget) |
| `mc/scene.py` | backgrounds, glints, payload rendering by homography with supersampling |
| `mc/markers.py` | tag textures and geometry, LED layout, labelling margin, blink code |
| `mc/detect.py` | LED detector (difference, registration, centroid, labelling), tag wrappers, IPPE, yaw |
| `experiments/sweep.py` | main, stress, size, averaging and false-positive sweeps |
| `experiments/blink.py` | blink-ID sequences |
| `experiments/timing.py` | compute benchmark |
| `experiments/error_budget.py` | system budget (edit the assumptions there) |
| `experiments/analyze.py` | figures and tables |
