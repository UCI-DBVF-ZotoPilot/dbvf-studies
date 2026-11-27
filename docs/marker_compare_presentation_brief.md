# Presentation brief: payload localization from a drone camera (2026-11-20)

The short version of REPORT.md, for slides.

**Status.** Everything is from a physically based simulation: radiometry, optics, sensor noise,
MJPEG, camera sway, glints, and real background plates. The exceptions are the two real-footage
results in Section 5. Nothing here is bench-tested yet. ASSUMED values are flagged.

The camera is an OV9281 (Arducam B0332): mono, global shutter, 1280x800 at 100 FPS, 70° field,
**no filter**. Filter results are shown alongside.

**Diagrams:**
- [figs/fig16_pattern_led_5cm.png](../marker_compare/figs/fig16_pattern_led_5cm.png): the 5x5 cm red-LED board;
- [figs/fig17_pattern_tape_5cm.png](../marker_compare/figs/fig17_pattern_tape_5cm.png): the 5x5 cm retro-tape version.

---

## 1. The answer in one slide

| | Active red LEDs | Retroreflective tape + drone light | Tag in the payload's end face (CAD) | CAD model, no marker |
|---|---|---|---|---|
| Power on the payload | yes | **none** | **none** | **none** |
| Works to 9.1 m (30 ft) unfiltered? | **yes**, if bright enough (below) | **yes**, 4 cm patches, ~10 W light on the drone | **yes** with a 30 cm face; 40 cm for 12 m | no (not a detector; yaw unreliable beyond ~6 m) |
| Identity | blink code, or layout geometry | layout geometry (≥ 540 distinguishable 5-point layouts) | 587 tag IDs | none |
| Yaw, p95 | 1.2-1.5° far; ≤ 0.23° close (PnP) | 1.0-1.7° | ~1° | 2.5-8°, flips |
| Hard failure | too little LED current; dense glints without code gating | sun near the anti-solar point; weak tape grades | sun glint on glossy print | symmetry, small features |

**The system limits lateral accuracy, not the marker.** The drone's attitude error (0.2°), the camera
mount and the calibration give these whole-system errors (95%):

| Altitude | Lateral error (calibrated) |
|---|---|
| 3 m | 2.6 cm |
| 6 m | 5.2 cm |
| 9.1 m | 8 cm |
| 12 m | 10.5 cm |

±2 cm holds below about 2.3 m. Every marker's own (vision) error is 10-100x smaller than these
figures.

## 2. Data for the models we trust most

### 2.1 Red-LED constellation, 30x30 cm, unfiltered (the most-tested design)

| What | Number |
|---|---|
| Detection at 9.1 m, 30 realistic glints | 0.98 |
| ... with 100 / 300 glints, or flickering "water" glints | **0.97-1.00** with code gating (old detector 0.02-0.50) |
| False detections with nothing in view | 0 in 2880 frames (1 at 300 glints) |
| Wrong IDs | 0 |
| First position after the LEDs appear | 70-110 ms |
| Minimum LED intensity at 9.1 m | **20 mW/sr per LED** (10 fails on the worst ground) |
| Lateral error (vision only), p95 | 0.19 cm |
| Yaw, p95 | 1.2-1.5° |
| 630 vs 660 vs 850 nm | the same unfiltered (850 needs 1.6x the power) |
| Adding a 660 nm filter later | 7-29x more LED contrast; does **not** remove glints |

### 2.2 The 50x50 mm PCB beacon (five 660 nm LEDs, rendered at image level)

The board is the v0.2.1 layout: four flat LEDs plus E on a 15 mm post, identity from geometry (see
the diagram). Results are for the hardest case: 9.1 m altitude, the beacon at the edge of the
70° view, the worst of grass, concrete and asphalt, full sun.

| Camera | Knee: mA per LED for near-full detection | Total peak current | Lit time, 350 mAh cell |
|---|---|---|---|
| **No filter** (QE(660) 0.55, ASSUMED) | **80-160 mA** | 400-800 mA | 1.3-0.7 h |
| No filter, if QE(660) is only 0.3 | ~320 mA | 1600 mA | 0.3 h |
| **660/30 bandpass** | **5-10 mA** (design point 20 mA) | 25-50 mA | 7-10 h |

- **Why the earlier "strong at 30 ft" impression held only with the filter.** In full sun every
  pixel of ground reflects light across the whole band. 20 mA per LED is 8.7 mW/sr, a point
  source competing with that, and below the 20 mW/sr floor found for the 30 cm design. The board
  was designed at 20 mA **for a filtered camera**: BEACON_PCB_v0.3 itself predicted contrast below
  the detection threshold without a filter.
- **Compared with descent_study.py's power model** (79 mA per LED unfiltered, 6.8 mA filtered, both
  with 3x margin): the image-level knee sits at about the model's design point. The model's 3x
  margin is therefore used up by things it left out: LEDs merging, MJPEG, glints, and the need to
  catch transitions reliably. Plan for the model's current times about 2-3.
- **At the extreme edge of the view** even unlimited light gives about 0.9 detection. Camera sway
  carries the beacon in and out of the frame. Toward the centre it is 0.97-0.99.

**If 160-320 mA per LED is possible (your question):**
- **Detection:** 0.91-0.95 on the worst ground at the field edge (QE 0.55), and 0.97-0.99 nearer the
  centre. So unfiltered works at 30 ft.
- **Average current:** 5 LEDs x I x 50% duty + ~15 mA for the MCU = **415 mA at 160 mA, 815 mA
  at 320 mA**.
- **Battery for the 2 h lit requirement:** about 830 mAh usable (≈ 1100 mAh cell) at 160 mA, about
  1630 mAh usable (≈ 2000 mAh cell) at 320 mA. The 350 mAh cell gives **0.7 h / 0.35 h**, and
  exceeds its own 1C rating.
- **Peak current:** 0.8-1.6 A. That is beyond the XIAO's 600 mA 3.3 V regulator, so the LEDs need
  their own drivers from the battery. About 0.3-0.7 W per LED while lit; the OSLON is rated to
  1 A, but it needs copper for heat.
- **Cheapest alternatives:**
  - a 660/30 filter disc (~$12): 20 mA is enough, 4-5 h lit;
  - a 10 cm board: the dots separate earlier, but the current needed for detection is unchanged,
    since it is set by the LED's intensity, not its spacing.

DESCENT_TABLE

### 2.3 Retroreflective tape (passive), 30x30 cm

| What | Number |
|---|---|
| Detection 1-12 m | **0.95-1.00** (diamond-grade tape, 4 cm patches, 10 W 850 nm light on the drone in ±30°) |
| Light power | 3 W fails at 9-12 m (a cliff); 10 W works; 12.5 W electrical while blinking |
| Tape grade | diamond grade to 12 m; high-intensity to ~9 m; glass-bead engineering grade fails at ≥ 9 m |
| Patch size | 4 cm to 12 m; 2 cm to ~9 m |
| Sun behind the drone | 0 at 5° from the anti-sun direction, 0.86 at 15° (high-sun conditions only) |
| Water / dirt (R_A halved) / 10 stray retroreflectors | 0.85 / 0.92 / 0.55 (no false detections) |
| Lateral / yaw p95 | 0.1-0.7 cm / 1.0-1.7° |
| **On a 5 cm board** | not simulated. A 10 mm disc is 1 px at 9 m, so expect ~4.5 m range (diagram) |

### 2.4 Tag built into the payload (passive)

| Placement | Works to | Yaw p95 |
|---|---|---|
| End face, 20 / 30 / 40 cm diameter (two-tone plastic or print) | ~6 / **9.1** / 12 m | ~1° |
| Wrapped round a lying cylinder | only when facing up within ~15-30° | |
| Same-colour embossed relief | 0-5% (shadow-only contrast) | |
| Same tag + printed ring code for ID | read 84-100% whenever the tag is found; 0 wrong | |

## 3. The CV pipeline, step by step (for you to rewrite)

The detector used for every active-light result (mc/gating.py), per frame at 100 FPS:

1. **Undo the camera's motion.**
   - The drone's gyro says how the camera rotated since the last frame. Warp the previous frame
     by that rotation (a homography, `K · R · K⁻¹`).
   - A small image-based correction (phase correlation) removes the remaining sub-pixel shift. If
     it ever claims more than 3 px it is ignored, because the gyro is trusted.
2. **Subtract.** The new frame minus the warped previous frame. Anything static cancels: ground,
   payload body, still glints. What survives is what changed: lights switching on or off, moving
   or flickering glints.
3. **Find events.**
   - Bright spots in the positive difference are "turned on"; in the negative, "turned off".
   - Only spots above 6x the image's noise level (measured robustly with a median) count.
   - A spot must really be dark in its "off" frame, which rejects edge artefacts from imperfect
     alignment.
   - Within a few pixels, only the strongest spot is kept.
4. **Track every spot over time.** Each event joins the nearest track (moved forward by the gyro
   prediction), or starts a new one.
5. **Check the timing (code gating).** The beacon blinks a known Manchester code with 20 ms slots.
   A real LED can only switch after exactly 2, 4, 6 or 8 frames, alternating on/off.
   - Each track counts how many consecutive switches obeyed that rule (its "chain").
   - A glint flickering at random passes one gap with at most 1/3 probability, so passing three in
     a row is ≤ 1/27.
   - **Only spots with a chain of 3 or more may be used.**
6. **Find the payload's pattern.** Among the gated spots, find the set that matches the known
   layout up to rotation, scale and shift. With identical LEDs, try every labelling (5! = 120) and
   keep the best fit; a deliberately asymmetric layout makes the right one win by a wide margin.
   For the 3-D 5 cm board, the fit is a full pose solve for each labelling.
7. **Pose.**
   - **Far (dots merged, 5 cm board above ~2.7 m):** take the centroid of the cluster. Its
     direction times the rangefinder height gives the lateral position. That is what ArduPilot's
     `LANDING_TARGET` message takes.
   - **Near (dots separate):** PnP, which finds the position and rotation that best reproduce the
     dots' pixel positions from their known 3-D layout. The IMU's tilt is fused in ("gravity-aided"),
     because on a small target tilt and sideways shift are hard to tell apart.
8. **Identity.**
   - **From the code:** read the parity-checked 8-bit word from the tracks' on/off history (0.48 s).
   - **Or from the layout geometry itself:** each payload gets a different pattern.
9. **Exposure.** Meter so nothing important clips. On dark asphalt, white tape or paper clips under
   ground-metered auto-exposure; close in, the drone lowers exposure to keep the LEDs at about
   200/255.

**For the retroreflective tape** the drone switches its own light. So step 5 becomes simpler and
stronger: accept events only in the frames where the drone knows its light switched, with the right
sign ("known-phase gating").

## 4. Comparison of ways to identify payloads

| Method | IDs | Time to ID | Needs | Errors seen | Weak point |
|---|---|---|---|---|---|
| Blink code (8 bits + parity, Manchester, 0.48 s) | 256 | 0.48-1.2 s | powered LEDs | 0 wrong IDs | slower; one missed transition delays it |
| Layout geometry (5 points, 30x30 cm) | ≥ 540-2500 | instant, from the first pose | the payload's pattern built in | 0 decode errors in 1200 tests | needs ≥ 4-5 points visible; tilt tolerance |
| AprilTag ID (tag36h11) | 587 | instant | a tag ≥ 30 cm for 9 m | 0 wrong IDs (hamming-0 decoding) | glint on glossy print; size limits range |
| Same tag + ring code | 128 | instant | per-unit marking | 0 wrong; read 84-100% | needs the tag found first |
| tag16h5 (small family) | 30 | instant | | **false IDs in 1-4% of frames** | do not use |
| Colour code | | | | | **impossible**: the camera is monochrome |
| CAD shape alone | none | | | | identical payloads cannot be told apart |

## 5. Real-footage work (the beacon project, dbvf_beacon_detect/FINDINGS.md)

**The daytime clip of 2026-11-18, 16:09** (`ProtoCam_..._160911`; phone, 100 FPS, hand-swayed):
- **Setup:** a red LED on a breadboard on an upside-down laptop, about **11.3 m (37 ft)** away,
  blinking at 1 Hz.
- **Signal:** the LED was too small to see in any single frame, only an 11-13 DN step over a
  2x2 px core.
- **Detection:** found by per-pixel matched filtering (lock-in demodulation) of the blink frequency
  over the 7.5 s clip, ranked **#1 in the whole frame**. It needed **more than 6 s** at 1 Hz
  through the phone's H.264 encoder.
- **Confound:** the phone encoder put a keyframe every 1 s, the same rate as the blink, which
  produced false hits until regressed out.
- **Viewing angle:** the view was nearly horizontal (the LED seen far off its axis), so a drone
  looking down should see it brighter.

**The night clips of 2026-11-18** (nine clips, the same lawn scene, lit by streetlights; firmware v2
with crystal timing):
- **Detection:** the beacon was **found blind in all 7 beacon-on clips**, ranked #1 at its exact
  blink rate (1.000 or 12.300 Hz).
- **No false alarms:** none in the 2 beacon-free clips.
- **Faintest catch:** a **0.6 DN** step at 12.3 Hz, invisible in every frame, detected after 61 s.
- **Labels:** the detector flagged 2 mislabelled clips on its own.
- **Coding:** faster blinking and coded waveforms resist clutter better than a 1 Hz square wave.
  Scene clutter matches square waves, not codes.

These are **real measurements**, but with a phone camera and H.264 video, not the OV9281's MJPEG.
The night scene was streetlit, not moonlit. No daylight nadir drone footage exists yet.

## 6. What is assumed (say this on the slide)

- **The OV9281's visible QE is unpublished:** 0.55 at 660 nm ASSUMED. At 0.3 the unfiltered beacon
  needs about 4x the current.
- **Optics and codec:** lens blur σ 0.8 px, MJPEG quality 80, and camera sway of 10 °/s are
  assumptions.
- **Glints:** the density and flicker statistics are modelled. A real glint recording is the first
  bench test.
- **Tape:** R_A values are typical catalogue-style figures, not measured.
- **Battery and driver:** figures use datasheet typicals.
- **The 50 mm beacon:** this is its first image-level test. descent_study.py was a geometry and
  error Monte Carlo.
