# LED constellation vs AprilTag for nadir payload pose (OV9281, 3-12 m, daylight)

Synthetic-first study, 2026-11-18; extended 2026-11-19 for an unfiltered camera (Section 11). Everything here comes from a physically based simulation (radiometry,
optics, sensor noise, MJPEG, camera sway, real background plates). No flight or bench data yet.
All code is in this folder; every number can be regenerated (see "Reproduce" at the end).

## 1. Answer first (updated 2026-11-19: the camera stays unfiltered)

**Decision taken since the first version:** no optical filter on the camera for now, because it must
also serve general-purpose vision (payload edges, ground symbols, tags). A filter may come later. The
original answer, which assumed a 940 nm bandpass, is kept below as Section 1b. Section 11 has the
new work behind this update.

**Recommendation: an unfiltered red LED constellation with a blink-code ID and per-candidate code
gating (K = 3), plus a 20 cm tag36h11 printed in the centre of the same lid for the final approach.**

- **LEDs:** five **660 nm deep-red LEDs, at least 50 mW/sr each** toward the camera (design the
  driver for 100 mW/sr). 630, 660 and 850 nm perform the same unfiltered. 660 nm is chosen because a
  later 660 nm bandpass then multiplies the LED contrast by 7-29x with the same beacons.
- **Code gating, K = 3:** a bright spot may enter constellation labelling only after it has made 3
  consecutive on/off transitions with the blink code's timing (gaps of 2, 4, 6 or 8 frames,
  alternating sign). This fixes the glint failure. The first pose comes about 100 ms after the
  LEDs come into view.
- **Lid layout:** 20 cm tag (quiet zone included) in the centre, the five LEDs outside it on the
  matte-black lid. **Do not put the LEDs in the tag's white quiet zone.** On white paper the LEDs
  vanish whenever the paper clips (Section 11.5).
- **Gyro-aided registration:** warp the previous frame by the gyro's rotation before differencing
  and tracking. Image-only registration misses camera roll.

| At 9.1 m (30 ft), unfiltered, 30x30 cm area | Old pair detector | Gated, K = 3 |
|---|---|---|
| Detected after lock, 30 realistic glints (static, flickering, drifting) | 0.98 | 0.98 |
| ... 100 / 300 glints | 0.50 / 0.02 | 1.00 / 0.97 |
| ... 100 "sparkle" glints (all flicker, like water) | 0.05 | 0.99 |
| False constellations per empty frame (worst glint case) | 0.005 | 0.0003 (1 in 2880 frames) |
| Wrong IDs | 0 | 0 |
| Blink ID decoded in 1.2 s | 0.88 (30 glints) / 0 (300) | 0.96-1.00 |
| First valid pose (median) | 20 ms (30 glints) / 800 ms (300) | 70-110 ms |
| Minimum LED power for ≥ 95% detection and ≥ 80% ID at 9.1 m | (not measured) | **20 mW/sr** (10 fails) |
| Lateral p95 (bearing x known height) / yaw p95 | | 0.19 cm / 1.2-1.5° |

**Final approach (1-3 m)**, 20 cm tag + LEDs on black, best estimate available:
- **Detection:** 1.00 in every case tested, including a sun glint on the tag, 4 px motion blur and
  both exposure policies.
- **Lateral p95:** 0.01-0.06 cm.
- **Yaw p95 from PnP:** 0.04-0.23° (0.56° with 4 px blur at 3 m).
- **Either feature alone fails somewhere:** the tag alone is 0% under a sun glint. LEDs in the quiet
  zone fall to 0.04-0.67.

**System accuracy is unchanged (Section 6), and it still sets the limit:**
- ±2 cm lateral (95%) holds below about 2.3 m, and ±5 cm below about 5.7 m.
- At 9.1 m the calibrated system error is 8 cm (2σ). Yaw is about 1.1-1.6° (95%).
- Vision contributes under 0.3 cm everywhere. The passive tag does not buy accuracy on the final
  approach, because LEDs alone are already 30x better than the system budget. What it buys is a
  second, independent detection and a sub-0.1° PnP yaw.

**What a later 660 nm bandpass buys with the same beacons (Section 11.3):**
- **Contrast:** 7.4x on concrete and asphalt, 29x on grass. With the filter, 5 mW/sr already
  gives 0.99 (unfiltered: 0.33).
- **Not glint immunity:** glints are reflected sunlight and pass the filter. On grass they get
  3.7x brighter relative to the ground. The code gating is what handles glints.

### Conditions

1. LEDs at least **50 mW/sr** (20 mW/sr is the measured minimum at 9.1 m; 50 gives 2.5x margin
   there and 1.45x at 12 m), 660 nm, Lambertian or wide beam.
2. **Code gating with K = 3.** K = 2 fails with dense glints (0.46-0.49). K = 4 adds about 30 ms and
   no robustness.
3. **Gyro rotation for registration and track prediction** (frame-to-frame rotation, about 0.02°
   accurate). Phase correlation then removes only the residual shift.
4. Score and solve **in the frame where the LEDs are lit**: frame k for a 'turned on' event, k-1
   for 'turned off'.
5. Everything from the first version that does not depend on the filter still holds:
   - bearing x rangefinder height for lateral;
   - calibration of intrinsics, mount and time offset;
   - ROI tracking on the Orin Nano;
   - tag36h11 only, hamming 0, never tag16h5.
6. **On the Orin Nano**, the gated pipeline costs 49-70 ms per full frame on this PC. That is
   measured with 6 processes running, and includes evaluating four K values. Acquisition therefore
   needs a burst of about 10 consecutive frames, processed at whatever rate the CPU allows (a
   latency of about 0.5 s), then ROI tracking at frame rate (Section 11.6).

## 1b. Original answer (2026-11-18): assumes a 940 nm bandpass on the camera

> Kept for the record, and as the design to switch to if a filter is added later. Points that
> Section 11 overturns are marked **Superseded**.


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
   **Superseded (Section 11):** the 0.17 came from an unrealistic glint model. With per-candidate
   code gating (K = 3), unfiltered red LEDs hold 0.97-1.00 even with 300 glints, and need only
   20 mW/sr at 9.1 m. A filter adds 7-29x contrast but does not remove glints.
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
   constellation per 80 empty frames on asphalt. **Superseded by code gating** (Section 11.1): K = 3
   timing-checked transitions per candidate before labelling. That gave 0 false constellations in
   2880 empty frames, except 1 at 300 glints.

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
sub-millimetre bearing of the tag at low altitude. **Superseded in part (Section 11.5):** the LEDs
must not sit on the tag's white paper, where they vanish when the paper clips. Use a 20 cm tag in
the centre with the LEDs outside it on black. Laser toner is carbon black, which also absorbs at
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
- **Superseded (Section 11.1-11.3):** the glint model here (15 new random glints per frame) is
  harsher than a realistic mix, and a bandpass filter does not dim glints relative to the sun. Read
  the next bullet with that in mind.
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
| `mc/gating.py` | (Section 11) events, tracks, per-candidate code gating, ID from tracks |
| `experiments/unfiltered.py` | (Section 11) 1.2 s sequences: gating K, wavelength, power, filter upgrade |
| `experiments/hybrid.py` | (Section 11) final approach 1-3 m: LEDs, tag, hybrid lids |
| `experiments/analyze_unfiltered.py` | (Section 11) figures 7-10 and results/tables_unfiltered.md |

## 11. Update 2026-11-19: unfiltered camera

The camera stays unfiltered so it can also do general-purpose vision. This section answers four
questions for that case:

1. how to fix the unfiltered LED's glint failure;
2. which LED wavelength to use, and what a later filter adds;
3. how much LED power is needed;
4. whether passive features help on the final approach.

New code:
- [mc/gating.py](mc/gating.py): events, tracks, code gating, ID from tracks;
- `scene.GlintField`: three kinds of glint;
- [experiments/unfiltered.py](experiments/unfiltered.py): 1.2 s sequences;
- [experiments/hybrid.py](experiments/hybrid.py): 1-3 m;
- [experiments/analyze_unfiltered.py](experiments/analyze_unfiltered.py).

All tables are in [results/tables_unfiltered.md](results/tables_unfiltered.md). Nothing here used
the GPU. The system crash and WHEA logs were checked first: no new events since the known
2026-11-18 crashes.

### 11.1 Per-candidate code gating: how it works

**Why the old detector fails.** Without a filter, a sunlit glint can be as bright as an LED. The old
detector looks at one ON-OFF frame pair, keeps the 12 brightest blobs and searches them for the
constellation. A glint that happens to flicker between those two frames looks exactly like an LED
switching on. When flickering glints outnumber the LEDs, they push the LEDs out of the top 12.

**What glints cannot fake: the code's timing.** The LEDs blink a Manchester code with 2-frame slots
(Section 3.6). Data runs last 1 or 2 slots. The sync holds 3. Where a word meets the next sync, a run
can reach 4 slots: a final `[0,1]` followed by sync `111`, or sync `000` followed by a first bit
`[0,1]`. So between two transitions of a real LED there are **exactly 2, 4, 6 or 8 frames**, and the
signs alternate (on, off, on, ...). The LED clock is free-running (±50 ppm), but drift over a few
slots is far below one frame, so the gaps are exact integers.

**Pipeline per frame k** (`gating.Gater.push`):

1. **Register** frame k-1 onto frame k:
   - first the gyro's rotation, `H_gyro = K R_rel K⁻¹`;
   - then phase correlation for the residual shift.

   The total map is `H = T(shift) · H_gyro`. A translation alone cannot follow camera roll
   (0.1° per frame at 10 °/s moves a point 250 px from the centre by 0.4 px). The black lid's edge,
   6 cm from the LEDs, then leaves crescents that merge with the LED blobs.
2. **Events:**
   - take blobs in `+d` ("turned on") and `-d` ("turned off"), with `d = frame_k − H(frame_k-1)`,
     above 6σ (robust MAD noise);
   - keep only blobs whose source is really dark in its "off" frame;
   - suppress weaker blobs within 4 px of a stronger one (non-maximum suppression). This drops the
     MJPEG ringing fragments around a saturated LED, and the second half of a drifting glint's
     +/− pair.
3. **Tracks:**
   - every event joins the nearest track within 4 px, after the track has been carried forward
     by H;
   - 4 px is under half the smallest LED spacing at 12 m (10.7 px).
4. **Chain:**
   - a new event extends the track's chain if its sign is opposite to the last event and the gap
     is 2, 4, 6 or 8 frames;
   - otherwise the chain restarts at 1;
   - more than 10 frames without an event resets the chain.
5. **Gate:**
   - only tracks with chain ≥ K that transitioned in this frame may enter the constellation
     labelling (Section 3.5), and they must all share the same sign;
   - the points are those measured in the frame where the LEDs are lit: frame k for "on", k-1 for
     "off", mapped back through H⁻¹;
   - the pose then comes from IPPE as before.
6. **ID:**
   - the blink word is decoded from the event history of the constellation's own tracks, using
     every event, including those before the gate opened (`decode_from_tracks`);
   - a frame counts as a transition if most member tracks saw one there.

**Why K = 3 is enough** (the maths). Take a glint fixed on the ground that switches state with
probability q in each frame. The gap until its next switch is n frames with probability
`q (1 − q)^(n−1)` (geometric). So

    P(gap ∈ {2, 4, 6, 8}) = q(1−q) + q(1−q)³ + q(1−q)⁵ + q(1−q)⁷  ≤ 0.33   (largest at q ≈ 0.5)

and passing K events needs K − 1 valid gaps: **≤ 0.33, 0.11 and 0.04 for K = 2, 3 and 4**. A false
pose needs more than that. At least 4 such glints must pass in the same frame with the same sign,
and fit the LED layout to within 5% (the nearest wrong labelling is 18-31% away). A glint that
drifts across the ground leaves a + and a − blob each frame, so its gaps are 1 frame: it never
passes.

**Cost.** K extra transitions before the first pose: about 2 slots each, so K = 3 means about
60-100 ms after the LEDs come into view.

**Glint model** (`scene.GlintField`, ASSUMED mix, one third each). Brightness is 2-20x the sunlit
ground, often saturating.
- **Static:** fixed on the ground. Cancels in the registered difference.
- **Flickering:** fixed position, switching on and off with its own probability q ∈ [0.2, 0.8] per
  frame (ripples, leaves, foil).
- **Drifting:** constant brightness, moving 0.5-3 px per frame (a car, sparkle travelling over
  water).

All of them move with camera sway. Two stress variants: 100 and 300 glints of the same mix, and
100 "sparkle" glints that all flicker.

> **This supersedes the glint model of the main study.** There, 15 static glints were joined by
> 15 brand-new glints at random positions in *each* frame of every pair: in effect 30 one-frame
> flashes per pair. That model produced the "17% with 30 glints" result for the unfiltered red LED
> (Section 4.3). With the realistic mix above, the same old detector holds 0.98 at 30 glints. It
> collapses at 100-300 glints, or when every glint flickers.

**Gyro (ASSUMED).** Frame-to-frame rotation known to 0.02° (1σ per axis), covering MEMS noise and
camera-IMU timestamp jitter. The flight controller's IMU provides this. Without a gyro, tracks
split across the 8-frame gaps when the camera rolls. The first version of the tracker did exactly
that, and lost the ID.

### 11.2 Results: K = 2, 3 and 4 against the old detector

9.1 m, 630 nm unfiltered, 200 mW/sr. 24 sequences of 1.2 s per glint condition (8 each on grass,
concrete and asphalt), plus 24 empty sequences (2880 frames). "Detected" = share of LED transitions
with a correct pose after the first one (bearing within 5 cm, yaw within 10°).

![gating](figs/fig7_gating.png)

| Glints | Detector | Detected | First pose, median ms | ID in 1.2 s | False constellations per empty frame |
|---|---|---|---|---|---|
| 30 mixed | old pair detector | 0.98 | 20 | 0.88 | 0.0003 |
| | K = 1 (all blobs, no timing) | 1.00 | 20 | 0.96 | 0 |
| | K = 2 | 0.99 | 40 | 0.96 | 0 |
| | **K = 3** | **0.98** | **70** | **0.96** | **0** |
| | K = 4 | 0.98 | 120 | 0.96 | 0 |
| 100 mixed | old pair detector | 0.50 | 75 | 0.17 | 0.0010 |
| | K = 1 | 0.30 | 155 | 0.92 | 0.0003 |
| | K = 2 | 0.99 | 75 | 1.00 | 0 |
| | **K = 3** | **1.00** | **110** | **1.00** | **0** |
| | K = 4 | 0.99 | 145 | 1.00 | 0 |
| 300 mixed | old pair detector | 0.02 | 800 | 0 | 0.0031 |
| | K = 1 | 0.00 | none | 0 | 0 |
| | K = 2 | 0.49 | 100 | 1.00 | 0 |
| | **K = 3** | **0.97** | **95** | **1.00** | **0.0003** |
| | K = 4 | 0.98 | 130 | 1.00 | 0 |
| 100 sparkle | old pair detector | 0.05 | 195 | 0 | 0.0052 |
| | K = 1 | 0.00 | none | 0 | 0.0010 |
| | K = 2 | 0.46 | 90 | 1.00 | 0 |
| | **K = 3** | **0.99** | **100** | **1.00** | **0** |
| | K = 4 | 1.00 | 125 | 1.00 | 0 |

- **No wrong IDs** with any detector, and **no wrong poses** on the payload with K ≥ 2.
- **K = 1 is worse than the old detector in dense glints.** Without the timing check, every glint
  event is a candidate. The labelling then tries only the 10 brightest, and glints win.
- **K = 2 lets about a third of the flickering glints through** (the 0.33 above), enough to crowd the
  labelling at 300 glints.
- **K = 3 holds 0.97-1.00 in every condition.** It produced one false constellation in 2880 empty
  frames at 300 glints. It gives no wrong ID, because the ID needs a full parity-checked word.
- **K = 4 gains nothing measurable** and costs about 30 ms more to the first pose.
- **Concrete is the hardest ground** (0.90-0.95 at K = 3 in some cells). Its low texture makes the
  noise estimate small, so the lid-edge residue reaches threshold more often.

### 11.3 LED wavelength, and what a later filter adds

Gated with K = 3, 200 mW/sr, 30 glints. 8 sequences per ground and altitude.

![wavelength](figs/fig8_wavelength.png)

| LED | 6 m: detected / ID | 9.1 m: detected / ID | 12 m: detected / ID | Lateral p95 6 / 9.1 / 12 m (cm) | Yaw p95 (deg) |
|---|---|---|---|---|---|
| 630 nm, no filter | 0.98 / 1.00 | 0.98 / 0.96 | 0.96 / 0.92 | 0.11 / 0.19 / 0.29 | 1.2-1.5 |
| 660 nm, no filter | 0.97 / 0.92 | 0.98 / 1.00 | 0.97 / 0.96 | 0.12 / 0.17 / 0.26 | 1.1-1.2 |
| 850 nm, no filter | 0.97 / 1.00 | 0.91 / 0.88 | 0.98 / 0.96 | 0.13 / 0.19 / 0.27 | 1.0-1.7 |
| 660 nm + 660 bandpass | 0.94 / 0.92 | 0.97 / 0.92 | 0.96 / 0.92 | 0.11 / 0.15 / 0.22 | 1.1-1.2 |

**Without a filter, wavelength barely matters.** The camera integrates the whole sunlit spectrum,
so the background is the same for every LED. Only the sensor's QE at the LED's wavelength changes:

    C_unfiltered ∝ I · QE(λ_LED):   QE 0.56 (630 nm), 0.54 (660 nm), 0.36 (850 nm)

So an 850 nm LED needs 1.6x the radiant intensity of a red one for the same contrast. The
differences in the table (for example 850 nm at 9.1 m on concrete) are within the scatter of 8
sequences.

Practical differences:
- red is visible to people: a cue for ground crew, a nuisance for neighbours;
- 850 nm is invisible, and its eye-safety limits apply without a blink reflex;
- 660 nm deep-red emitters (horticulture parts) are efficient and cheap;
- **660 nm keeps the filter upgrade open.**

**What the 660 bandpass buys.** At 200 mW/sr every option is already near 1.00, so this test can't
show it. Radiometry (`mc/radiometry.py`) and a low-power run can:

| Ground | LED contrast, no filter | with 660 bandpass | Gain | Glints relative to ground, with filter |
|---|---|---|---|---|
| grass | 25 | 717 | **29x** (grass is dark at 660 nm) | **3.7x brighter** |
| concrete | 15 | 112 | 7.4x | 0.95x |
| asphalt | 56 | 424 | 7.6x | 0.98x |

(200 mW/sr at 9.1 m, brightest-pixel contrast against the ground.) Exposure grows from
0.03-0.1 ms to 0.2-1.4 ms, which is still short for 10 °/s of sway.

| 9.1 m, K = 3 | Detected, with 660 bandpass (worst ground) | ID | Detected, no filter |
|---|---|---|---|
| 1 mW/sr | 0.84 (0.53) | 1.00 | not run |
| 2 mW/sr | 0.93 (0.79) | 1.00 | not run |
| 5 mW/sr | 0.99 (0.96) | 1.00 | 0.33 |
| 10 mW/sr | 0.99 (0.96) | 1.00 | 0.94 |
| 200 mW/sr, 300 glints | 0.98 (0.94) | 1.00 | 0.97 |

So a later filter is worth about 7-29x in LED power. It does **not** remove glints: they are
sunlight, and they pass the filter just as the sun's own light does. The code gating handles glints
with or without it.

> **Superseded (Section 4.3 of the main study):** "the filter removes about 95% of the sunlight,
> and the glints with it" is wrong. The main sweep held glint brightness fixed relative to the
> ground under every filter, so the filtered LED simply outshone them.

### 11.4 Minimum LED power (unfiltered)

9.1 m, K = 3, 30 glints, 8 sequences per ground.

![power](figs/fig9_power.png)

| mW/sr | 630 nm: detected (worst ground) / ID (worst) | 660 nm: detected (worst ground) / ID (worst) |
|---|---|---|
| 5 | 0.33 (0.00) / 0.33 (0.00) | 0.33 (0.00) / 0.33 (0.00) |
| 10 | 0.93 (0.84) / 1.00 (1.00) | 0.94 (0.89) / 1.00 (1.00) |
| **20** | **0.98 (0.94) / 0.96 (0.88)** | **0.98 (0.94) / 0.96 (0.88)** |
| 50 | 1.00 (0.99) / 1.00 (1.00) | 0.98 (0.95) / 0.96 (0.88) |
| 100 | 0.98 (0.95) / 1.00 (1.00) | 0.97 (0.90) / 1.00 (1.00) |
| 200 | 0.98 (0.95) / 0.96 (0.88) | 0.98 (0.95) / 1.00 (1.00) |

- **Minimum: 20 mW/sr per LED** for ≥ 95% detection and ≥ 80% ID (pooled over grounds) at 9.1 m.
  The cliff lies between 5 and 10 mW/sr. At 5 mW/sr, two of the three grounds give nothing.
- Contrast scales as `I / h²`, so 20 mW/sr at 9.1 m equals 35 mW/sr at 12 m.
- **Specify ≥ 50 mW/sr** (2.5x margin at 9.1 m, 1.45x at 12 m) and size the driver for 100 mW/sr.
  The margin covers off-axis beam fall-off (a Lambertian LED loses cos θ), low sun, dust and ageing.
- This sweep used 30 glints. Dense glints were tested at 200 mW/sr only.

### 11.5 Final approach, 1-3 m: LEDs, tag or both

Unfiltered red LEDs at 200 mW/sr and tag36h11, with 30 glints and 25 trials per cell (grass,
concrete, asphalt). Each trial is one ON/OFF frame pair, using the pair detector (at 1-3 m the
LEDs outshine every glint).

Lids:
- LEDs alone on the black lid;
- a 30 cm tag alone on the grey lid;
- the 30 cm tag with the LEDs in its white quiet zone (|x| or |y| = 0.14 m, inside the 0.12-0.15 m
  band);
- a 20 cm tag in the centre with the LEDs outside it on the black lid.

Exposure:
- "ground": the ground at 30% of full scale;
- "tag-metered": the white paper at 70% of full scale, whatever the ground.

Failure modes: a sun glint on a glossy tag, and 4 px of motion blur.

![hybrid](figs/fig10_hybrid.png)

*"LEDs alone" (blue) sits at 1.00 throughout, hidden under the orange line.*

| Setup (detected / lateral p95 cm / PnP yaw p95 deg) | Baseline, 1-3 m | Sun glint on the tag | 4 px motion blur |
|---|---|---|---|
| LEDs alone, black lid | 1.00 / 0.03-0.06 / 0.07-0.23 | 1.00 (not affected) | 1.00 / 0.05-0.08 / 0.08-0.23 |
| 30 cm tag alone | 0.97-1.00 / 0.007-0.020 / 0.02-0.10 | **0.00** | 0.96-1.00 / 0.02-0.09 / 0.06-0.51 |
| 30 cm tag, LEDs in its quiet zone: LEDs | **0.09-0.67** (ground AE), 0.80-0.97 (tag-metered) | same | same |
| ... best available | 0.99-1.00 (the tag carries it) | **0.04-0.97** | 0.99-1.00 |
| **20 cm tag + LEDs on black: best available** | **1.00 / 0.010-0.017 / 0.04-0.19** | **1.00 / 0.03-0.06 / 0.07-0.23** | **1.00 / 0.02-0.05 / 0.04-0.56** |

- **LEDs in the quiet zone defeat the purpose.** Under ground-metered exposure the white paper clips
  (0.85 against the ground's 0.08-0.25). An LED on a clipped pixel adds nothing to the ON−OFF
  difference. Even with tag-metered exposure, the LEDs on paper reach only 0.80-0.97. So the LEDs
  are weakest exactly when the tag is glinting.
- **20 cm tag + LEDs on black is the hybrid to build.** One feature always survives: 1.00 in every
  cell. The 20 cm tag still decodes to about 9 m (2 px per cell; Section 4.4). Lit LEDs beside it
  did not stop the tag being found in the ON frame (0.96-1.00 against 0.97-1.00 in the OFF frame).
- **A joint 9-point fit (tag corners + LEDs) is no better than the tag alone.** The saturated LED
  centroids are noisier than the tag's line-fit corners. Use the tag when it is found, otherwise
  the LEDs.
- **Below about 4.5 m, take yaw from the PnP rotation** (0.02-0.23° p95 here). Close up, IPPE's
  tilt ambiguity is resolved. The 2-D similarity yaw has a floor of about 0.6-1.1° from tilt and
  off-axis viewing.
- **Accuracy is not where passive features help.** At 1, 2 and 3 m the calibrated system budget is
  0.87, 1.74 and 2.6 cm (2σ). The LEDs alone are at 0.03-0.08 cm. The tag adds availability (a
  second, independent feature) and a better yaw, not lateral accuracy.

### 11.6 Compute (unfiltered, gated)

Measured on this PC, one thread per sequence, with 6 sequences running at once (so slower than the
idle numbers of Section 7). The figures include evaluating four K values each frame.

| Glints | Gated pipeline, ms per 1280x800 frame | Old pair detector |
|---|---|---|
| 30 | 49 | 57 |
| 100 | 61 | 59 |
| 300 | 70 | 60 |

Most of the time goes to registration: a full-frame perspective warp plus phase correlation, twice
per frame. Blob extraction in both signs and the per-event darkness check take most of the rest. On
the Orin Nano (estimated 4-6x slower per core, Section 7), full-frame gating cannot run at 100 FPS.

Plan:
1. **Acquisition:** buffer about 10-15 consecutive frames (enough for 3 transitions plus a
   labelling) and process them as fast as the CPU allows: about 0.3-0.6 s latency on 2-3 cores.
2. **Tracking:** after lock, run the same pipeline in a window of about 160x160 px around the
   constellation, roughly 1/40 of the pixels, at 100 FPS. The gyro predicts the window.
3. The warp and the differencing map directly to VPI/CUDA if needed (not tested; no GPU work was
   done).

### 11.7 Bench test changes for the unfiltered design

Same plan as Section 8, with these changes:
- **No filter.**
- **Five 660 nm deep-red LEDs** (horticulture-class, about 100-300 mW/sr at 350-700 mA, with a wide
  beam, ≈ $10-20 for five) instead of the 940 nm ones.
- **A lid** with a 20 cm tag36h11 printed in the centre and the LEDs outside it on matte black.
- **Optionally a 660 nm 50 nm bandpass** (≈ $20-30) to measure the upgrade gain on the same day.
- **Log the IMU gyro** alongside the video, or use the drone's flight log with a timestamp sync,
  to test gyro-aided registration.

Add one test: point the camera at sunlit water, foliage or a car park for 30 s with the
constellation in view. That measures the real glint density and flicker statistics, which this
study only assumed.

**Pass criteria:**
- gated detection ≥ 95% at 9.1 m;
- 0 false constellations in 30 s of empty glinting scene;
- ID ≥ 80% per 1.2 s;
- first pose ≤ 150 ms;
- at 1-3 m, at least one of tag or LEDs detected in every frame with the sun glinting on the tag.

### 11.8 Limits of this update

- **The glint model is an assumption:** the mix, the densities and the flicker statistics. Real
  water sparkle may switch faster or slower than q ∈ [0.2, 0.8]. Very regular flicker near 25 Hz
  could mimic the code's timing better than the geometric model allows. A glint sequence from the
  bench test should replace it.
- **The gyro is assumed:** 0.02° per frame, timestamps aligned within the frame. The camera-IMU time
  offset of Section 6 has to be calibrated first.
- **Sample sizes:**
  - 24 sequences per gating condition (8 per ground): detection rates carry about ±0.05;
  - zero false constellations in 2880 empty frames means fewer than 1 in 960 frames (95%);
  - the hybrid used 25 trials per cell.
- **Sequences are 1.2 s.** The ID rate is "within 1.2 s". Longer looks only improve it.
- **Yaw p95 in the sequences is 1.0-1.7°,** higher than the 0.85° of single frames in the main
  study. Sway accumulates over the sequence, so the camera-payload tilt grows and the similarity
  fit's floor rises. Yaw still meets ±2° (system 95% about 1.6°). Correcting with the IMU attitude,
  or using the PnP yaw below 4.5 m, would lower it.
- **The renderer had an edge-case bug** (NaN when an LED fell outside the image). It was fixed in
  this update. It raised an error rather than corrupting results, and no earlier run hit it.

**Reproduce this update:**

```powershell
cd %USERPROFILE%\projects\dbvf_marker_compare
.venv\Scripts\python -m experiments.unfiltered --seqs 8 --procs 6               # ~45 min
.venv\Scripts\python -m experiments.unfiltered --seqs 8 --procs 6 --set filter  # ~8 min
.venv\Scripts\python -m experiments.hybrid --trials 25 --procs 6                # ~6 min
.venv\Scripts\python -m experiments.analyze_unfiltered                          # figs/fig7-10, results/tables_unfiltered.md
```
