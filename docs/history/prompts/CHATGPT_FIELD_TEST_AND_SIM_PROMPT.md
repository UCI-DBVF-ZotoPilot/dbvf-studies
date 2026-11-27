# Prompt: beacon prototype, field data collection, drop survival, and simulator fidelity

*Hand this whole file to the agent. It was written on 2026-11-20 by the session that ran the
simulations described below. Absolute Windows paths are used throughout, so it works from any
starting folder.*

---

## 0. Your role and what to hand back

You are helping an engineer who builds a vision-based landing and localization system for a drone
over a ground payload ("beacon"). Tomorrow they want to go outdoors and record the beacon from
30 ft down to 3 ft, then solve its pose (PnP) from that footage. Answer the six questions in
Section 3, in order, each with:

1. **A direct answer** (yes, no, or "yes if ..."), in plain language first.
2. **The reasoning and numbers**, with units, and **sources** (links) for every external fact.
   Mark anything you assume as **ASSUMED**.
3. **What to do**, as concrete steps or a checklist the engineer can follow tomorrow.

Also produce:
- **A one-page printable field checklist** (Section 3, Q4).
- **A minimal power and wiring plan** for a perfboard prototype (Q2-Q3), with a parts list. Mark
  what they likely own and what they would need. **Buy nothing; list only.**
- **A plan (not necessarily code) for the offline pipeline** that turns tomorrow's recordings into
  PnP results, reusing the existing code named in Section 1.

**Rules:**
- **Read-only** in every repository unless the engineer explicitly asks for edits. Never commit,
  stash, reset or switch branches.
- **Phone access:** show every adb command you propose; never read personal files off the phone;
  no phone screenshots.
- **Compute:** do not start GPU-heavy work. The machine had two crashes on 2026-11-18. Prefer CPU,
  at most 6 parallel workers.
- **Status:** separate *measured* from *simulated* from *assumed* in every answer. Almost
  everything here is simulated.

---

## 1. How to find your way around (read in this order)

There are three repositories and one notes folder. Start with the summaries, then go to code only
as needed.

### A. `%USERPROFILE%\projects\dbvf_marker_compare`: the simulation study (most relevant)

- **Summaries:**
  - `WEEKLY_SUMMARY.md`: plain-language overview. Read first.
  - `PRESENTATION_BRIEF.md`: key numbers, the CV pipeline in 9 steps, ways of identifying
    payloads, the real-footage results.
- **`REPORT.md`:** the full report.
  - Section 1: answer plus a comparison of all options.
  - Section 2: assumptions table (camera model).
  - Section 3: maths (pinhole, centroiding, PnP/IPPE, constellation labelling, blink code,
    renderer).
  - Section 6: system error budget. Section 7: compute.
  - Section 11: unfiltered camera, code gating, LED power, final approach.
  - Section 12: passive options (retro tape, CAD tag, markerless).
  - **Section 13 (the 50 mm PCB beacon) is not written yet.** Its results are in
    `results/tables_beacon.md`, summarised in Section 2 below.
- **`mc/`: the simulator and detector library** (Python, NumPy/SciPy/OpenCV):
  - `camera.py`: pinhole K, PSF, motion blur, Poisson and read noise, 10-bit ADC, 8-bit, MJPEG.
    **No lens distortion yet.**
  - `radiometry.py`: sun spectrum, ground reflectances, sensor QE (**visible part ASSUMED**),
    filters, LED contrast, exposure; `set_visible_qe()`.
  - `scene.py`: backgrounds, payload rendering by homography, camera sway, `GlintField` (static,
    flickering, drifting and illuminator-synchronised glints).
  - `beacon.py`: the 50 mm board (exact LED layout, LED intensity per mA, defocus,
    descent_study's error model and geometry).
  - `gating.py`: the detector (gyro-aided registration, ON-OFF events, tracks, code-timing gate K,
    known-phase mode, cluster mode).
  - `detect.py`: blobs, centroids, constellation labelling, IPPE, AprilTag wrappers.
  - `retro.py`, `cylinder.py`, `markers.py`: tape, cylinder ray-caster, tags and blink code.
- **`experiments/`:** the runnable studies, one per question. `beacon.py` (descent, power,
  glints) and `analyze_beacon.py` matter most here. Run as `.venv\Scripts\python -m experiments.X`
  from the repo root.
- **`results/`:** CSVs and `tables_*.md`.
- **`figs/`:** figures. `fig16_pattern_led_5cm.png` and `fig17_pattern_tape_5cm.png` are the
  5x5 cm layouts.

### B. `%USERPROFILE%\projects\dbvf_beacon_detect`: the beacon project (real footage, PCB design)

- `FINDINGS.md`, a dated log. Read:
  - 2026-11-18 "first detection, red LED, daylight";
  - 2026-11-18 "night recordings";
  - 2026-11-19 "simulation study ... close-range pose";
  - 2026-11-19 "codec arm (MJPEG)";
  - the PCB v0.3 entries.
- `docs/BEACON_PCB_v0.3.md` (design decisions), `docs/BOM_v0.3.md` (parts),
  `docs/beacon_layout_v0.2.json` (exact LED coordinates, mm).
- Models: `experiments/descent_study.py` (geometry/error Monte Carlo) and
  `experiments/power_budget.py` (LED current model).
- Detector on real video: `pipeline/stream_detect.py`; `pipeline/codes.py` for codes.
- Sibling firmware: `%USERPROFILE%\projects\dbvf_mock_active_ir_beacon` (ESP-IDF, blink
  envelope, PWM brightness levels).

### C. `%USERPROFILE%\AndroidStudioProjects\ProtoCam`: the phone camera app (camera output only)

The phone stands in for the drone camera. Read only what concerns the camera output:
- **`EXPERIMENTS.md`:** calibrated 1280x720 at 100 FPS, genuine sensor timestamps; the 1280x800 GPU
  output path.
- **`CLEANUP_AND_ROADMAP_PROMPT.md`, about lines 808-1010:** **RAW10 at exactly 100 FPS** through
  launch extras (the commands are there). Frames are the full 4096x3072 mosaic at about
  1.57 GB/s; up to 1000 frames (10 s) recorded cleanly.
- **Conversion:** `tools/raw-sequence-convert.py`. **Capture runner:** `tools/run-capture.ps1`.
- `TAKE_FORMAT.md` (take sidecars); `README.md` (file naming).
- `reports\OV9281 phone emulation scoping.md` and
  `research_notes\OV9281 phone emulation scoping\*.md`: the real drone camera's modes. The Arducam
  USB OV9281 gives MJPEG at 100 FPS but **YUY2 at only about 10 FPS** at 1280x800.

### D. Notes folder: `%USERPROFILE%\AppData\Roaming\Claude\side-session-notes\local_a5a20c4b-ee47-4a11-8e9d-5eece973b57e`

- `HANDOFF_raw10_1280x800_ui.md`: the plan to expose RAW10 and 1280x800 in ProtoCam's UI. Not
  built yet; RAW10 is adb-only today.
- `marker_compare_progress.md`: running status.
- `CRASHES_2026-11-18.md`: why GPU work needs care.

---

## 2. What is known now (context you need)

### Hardware

- **Drone camera (planned):** OV9281, Arducam B0332. Mono, global shutter, 1280x800, 100 FPS,
  70° horizontal field, fx about 914 px, f/2.8 ASSUMED. Over USB it delivers MJPEG.
  - The engineer now worries that **USB compression costs too much**, and is considering a **MIPI
    CSI** OV9281 on the Jetson Orin Nano.
  - Measured on phone footage: H.264 at 8 Mbps kept only 7-33% of the detection score, and MJPEG
    lost 60-70% on 1-3 px blobs.
- **The 50x50 mm beacon (v0.2.1 layout, PCB v0.3; not built):**
  - five 660 nm LEDs (ams OSRAM OSLON SSL 120 hyper red, GH CSSPM1.24), four flat at about ±20 mm,
    LED E raised 15 mm on a post;
  - one shared blink code; identity from geometry (best of 120 assignments);
  - XIAO ESP32-C6 MCU; 350 mAh protected LiPo (Adafruit #2750);
  - design current 20 mA per LED, chosen **for a camera with a 660/30 bandpass filter**.

### The filter decision

The camera is currently **unfiltered**, to keep general-purpose vision. Rendered results at
9.1 m, beacon at the edge of the field, worst ground, full sun:

| Camera | Current needed (knee) | Lit time on 350 mAh |
|---|---|---|
| Unfiltered | **80-160 mA per LED** at QE(660) 0.55 ASSUMED; about 320 mA at QE 0.3 | 0.35-1.3 h |
| 660/30 filter | **5-10 mA per LED** | 7-10 h |

**The engineer is considering 160-320 mA per LED unfiltered:**
- average current about 415 mA at 160 mA per LED, or 815 mA at 320 mA (5 LEDs, 50% duty, plus
  about 15 mA MCU);
- **2 h lit needs about 1100 mAh or 2000 mAh** respectively;
- 0.8-1.6 A peaks, beyond the XIAO's 600 mA 3.3 V regulator, so the LEDs need their own drivers.

### Rendered full descent of the 50 mm board (9.1 m to 0.15 m, image level, descent_study's nominal error model)

| Height | Lateral, world, median [p95] | descent_study.py |
|---|---|---|
| 9.1 m | 10.3-10.7 cm [18-31] | 11 [23] |
| 1 m | 1.0-1.3 cm | 1.1 |
| 0.3 m | 0.3 cm | 0.34 |

- **Where the dots resolve, yaw p95 is ≤ 1° from 2 m down** (0.35-0.64° at ≤ 1 m).
- **The models agree where the dots are separate.**
- **They differ at the 2-2.5 m hand-off.** With bright LEDs, bloom partly merges the dots, and the
  near-stage pose fails at the 95th percentile (up to 78 cm, and over 100° of yaw).
  descent_study.py did not model this. The engineer should **hand off at about 2 m or below**, or
  gate on PnP residuals and geometry.
- **Detection at 9.1 m:** unfiltered 20 mA 0.45; filtered 20 mA 0.93; unfiltered 160 mA 0.91.
- **Glints beside the board corrupt the far-stage centroid:** p95 rises from about 0.2 cm to
  1.6-3.4 cm.
- **Dense glints:** 300 glints cut 50 mm cluster detection at 9.1 m to 0.55-0.73.

### Real footage, measured (phone, H.264)

- **Daylight:** a red LED at about 37 ft, found as #1 in the frame by matched filtering of its
  1 Hz blink, but only after about 7 s.
- **Night (streetlit), 9 clips:** found blind in all 7 beacon-on clips at 1 Hz or 12.3 Hz; no false
  alarms in the 2 beacon-off clips.
- **No RAW10 footage and no nadir drone footage exist yet.**

### Battery and charger facts (from a quick search, 2026-11-20; verify)

- **XIAO ESP32-C6 charger:** about 100-120 mA, SGM40567-class, 4.2 V termination. Reportedly **no
  over-discharge cutoff**, so use a protected cell.
  - [Seeed wiki](https://wiki.seeedstudio.com/xiao_esp32c6_getting_started),
    [Seeed forum: low-voltage protection](https://forum.seeedstudio.com/t/does-xiao-esp32-c6-have-low-voltage-protection-for-li-ion-battery/292538),
    [CNX Software](https://www.cnx-software.com/2024/05/22/tiny-xiao-esp32c6-wifi-ble-and-802-15-4-iot-board-offers-up-to-16-gpio-pins/)
- **Adafruit 2000 mAh protected LiPo (#2011):** about 0.5 A rated discharge, enough for 20 mA per
  LED, **not** for 0.8-1.6 A peaks.
  - [Adafruit 2011](https://adafruit.com/products/2011),
    [Arrow listing](https://www.arrow.com/en/products/2011/adafruit-industries)
- **Adafruit 1200 mAh (#258):** retired.
  - [Pi Shop listing](https://www.pishop.us/product/lithium-ion-polymer-battery-3-7v-1200mah/)

### Stance on ML (the earlier recommendation)

Keep the deterministic chain (align, subtract, threshold, code gating, constellation match, PnP).
On the night clips, plain least-squares matched filtering ranked the beacon #1 in 6 of 6 clips;
the learned detector managed 3 of 6. If ML is used, put it in front (candidate or keypoint
detection) and keep PnP as the final step.

---

## 3. The questions

### Q1. Can the beacon survive a 30 ft (9.1 m) fall?

**Prerequisites.** Establish why it falls: dropped from the drone, or a worst-case accident? Is
the 15 mm post on LED E part of the falling body? Get the mass: estimate it from the BOM, about
20-40 g with a 350 mAh cell.

**Answer with:**
- **Impact physics:** free-fall speed `sqrt(2 g h)` ≈ 13.4 m/s without drag, versus a realistic
  terminal velocity for a small, light box. Impact energy; deceleration over a given crush distance
  (foam, TPU bumper, soft ground versus concrete).
- **Failure points:**
  - the LiPo: puncture, swelling, or connector pull, a fire risk;
  - LED domes and solder joints;
  - the post (E);
  - the XIAO's USB-C connector;
  - perfboard joints;
  - 3D-print layer splitting.
- **Mitigations:**
  - potting or conformal coat;
  - a TPU or foam shell;
  - a recessed or flexible post;
  - battery mounting and strain relief;
  - a smaller or flat-pack cell;
  - optionally a streamer or parachute.
- **A staged drop-test plan:** 1 m, 3 m, 6 m, 9 m; inspect, then power-cycle and check the LEDs
  and the layout geometry, since moved LEDs change PnP.
- **LiPo safety rules for drop testing.** Also whether to test with a dummy battery first.

### Q2. Can the prototype be a perfboard ("brown protoboard") board inside a 3D-printed chassis, for now?

**Answer with:**
- **Feasibility** at 20 mA per LED (filtered) and at 80-320 mA per LED (unfiltered). Cover heat
  (OSLON on perfboard has no thermal pad copper), wiring, and switching with MOSFETs.
- **Position accuracy.** PnP needs the true LED positions, and descent_study's nominal board error
  is 0.05 mm placement and 0.3 mm post height. Perfboard sits on a 2.54 mm grid, so the JSON
  layout won't land exactly on it.
  - **Recommendation:** build to the nearest grid holes, or drill a printed template, **then
    measure the as-built 3-D LED positions** (calipers, or a calibrated photo) and use those in
    PnP.
  - Explain how to measure the post-top LED's height and tilt.
- **How to mount the OSLON** (pads underneath) on perfboard: star boards, or a different through-
  hole or PLCC 660 nm LED for the prototype. **Flag the photometric difference** if the LED changes;
  the current-versus-detection numbers then change.
- **A chassis sketch:** a matte black face, LEDs flush, a battery compartment, a switch, and USB
  access.

### Q3. How can the board be powered without a custom PCB?

**Compare, with sources:**
1. **A USB power bank** into the XIAO USB-C, and 5 V to the LED drivers. Likely the simplest and
   safest for tomorrow, with plenty of current.
2. **A protected 1S LiPo** on the XIAO battery pads. Charging about 100-120 mA; no over-discharge
   cutoff on the XIAO, so a protected cell is required. Check discharge ratings against the LED
   peaks.
3. **A protected 18650** (2500-3500 mAh, multi-amp) in a holder, for 160-320 mA per LED.

**For each:** run time at 20, 80, 160 and 320 mA per LED (50% duty, plus about 15 mA MCU); peak
current; whether the 3.3 V rail can be used (the 600 mA regulator); a resistor or constant-current
driver per LED. Name a **driver approach** (for example a logic-level MOSFET plus resistor from
the battery or 5 V, or a small constant-current driver) and compute resistor values and
dissipation.

**Firmware:** confirm the blink code timing (2-frame slots at 100 FPS = 20 ms; Manchester; sync
plus 8-bit ID plus parity) against `dbvf_mock_active_ir_beacon`. That firmware currently blinks
1 Hz or 12.3 Hz square waves with PWM brightness levels. Say whether to flash the shared Manchester
code or keep 12.3 Hz for the first field test, and why.

### Q4. How to collect data tomorrow from 30 ft down to 3 ft, and measure the height (ground truth)

This is the most important deliverable. **Prerequisites:** which camera records (phone through
ProtoCam, as RAW10 or 1280x800 encoded; or the OV9281 USB on a laptop), whether a drone is
available, and what tall structure they can use.

**Propose geometries, ranked by practicality and fidelity:**
- **Vertical, from a balcony, window, roof edge or a pole** (nadir view, the true geometry). The
  height is measured with a laser distance meter or a tape dropped to the ground.
- **Horizontal proxy:** the camera on a tripod, the beacon on a stand or wall at measured distances
  of 3-30 ft (laser meter or tape). This is the easiest way to get exact distances. The sun angle
  and background differ from a nadir view.
- **A drone,** if available: barometric and GPS height are poor ground truth, so use a laser
  rangefinder or a tape-marked tether.

**Ground truth to capture at each station:**
- the distance or height (laser, ±1-3 mm);
- the beacon's yaw (a protractor or printed angle sheet under it);
- the camera's tilt (the phone's IMU, or a level);
- the lateral offset (a tape measure);
- time and sun conditions.

**Camera settings and recording:**
- **Manual exposure and ISO, locked.** Daylight about 0.03-0.1 ms; avoid auto-exposure.
- **Use the RAW10 100 FPS path** for at least a few stations. It is adb-only today, so give the
  exact commands from `CLEANUP_AND_ROADMAP_PROMPT.md` and show every adb command. Also record
  1280x800 encoded for comparison.
- Note storage: RAW10 is about 1.57 GB/s, so bursts of 3-5 s per station.
- **Before or after the session:** a checkerboard calibration set (15-25 views) for K and
  distortion; a still photo of the beacon with a ruler, for as-built LED positions.

**The station plan:** heights or distances of 30, 25, 20, 15, 12, 10, 8, 6, 5, 4 and 3 ft. At each,
record the LEDs blinking, then LEDs off for background. Include at least one station at the frame
edge, on grass and on concrete, and one with a reflective object nearby (glints).

**A printable field checklist,** in the order things happen.

**The offline pipeline plan:**
1. Convert RAW10 (`tools/raw-sequence-convert.py`) or decode MP4.
2. Calibrate K and distortion (`cv2.calibrateCamera`).
3. Undistort the centroids.
4. Detect with `mc/gating.py` (code gating; for a square-wave blink, adapt the timing rule or use
   `dbvf_beacon_detect/pipeline/stream_detect.py`).
5. Far stage: cluster centroid. Near stage (below about 2 m): the 120-assignment SQPnP with the
   as-built layout. See `experiments/beacon.py` `solve_unlabelled` and the gravity-aided block.
6. Compare with the measured distance and yaw.

**Say what the first test can and cannot validate:** LED brightness against distance, the QE
assumption, centroid jitter, PnP accuracy against height, and the hand-off behaviour near 2 m.

### Q5. How accurate is the simulator, and should an existing tool replace or check it?

- **Review `mc/` critically** for:
  - radiometry (spectra good to about ±2x; QE visible part ASSUMED);
  - LED model (Lambertian, intensity linear in current);
  - PSF (Gaussian; defocus from a thin lens);
  - noise (Poisson plus read noise; no DSNU/PRNU, no dark current);
  - MJPEG (OpenCV JPEG standing in for the camera's encoder);
  - sway;
  - the missing **lens distortion**;
  - and anything else missing.
- **Lens distortion "shader" for the OV9281's M12 lens:** propose how to add Brown-Conrady
  (k1, k2, k3, p1, p2) or a fisheye model in `mc/camera.py`, via `cv2.initUndistortRectifyMap`
  and `cv2.remap`, inverting correctly for rendering. Give realistic coefficient ranges for a 70°
  M12 "low distortion" lens, with sources, and say how tomorrow's checkerboard will replace them.
- **Existing tools that model LEDs and a photosensor,** compared on spectral rendering, emission
  of small sources, exposure integration of blinking (a pulse inside a frame), sensor noise, codec,
  distortion, ease of use and cost:
  - ISETCam / ISET3d (Stanford camera simulation);
  - Mitsuba 3 (spectral, differentiable);
  - pbrt-v4;
  - Blender Cycles (photometric emission; no sensor model);
  - NVIDIA Isaac Sim (RTX camera, reportedly no per-frame exposure integration);
  - AirSim / Colosseum (Unreal);
  - Gazebo camera plugins (noise, distortion);
  - CARLA.

  Recommend one to **cross-check** our simulator on a few scenes; whether to replace it is
  unlikely to be worth it.
- **A validation plan:** which quantities from tomorrow's footage (LED peak DN against distance and
  current, blob width against distance, centroid noise, ground texture statistics, glint counts)
  check which simulator assumptions, and how to fit the unknowns (QE at 660 nm, PSF sigma, MJPEG
  quality) from them.

### Q6. Should something "barebones" be trained in the simulator?

- **State the trade-off honestly,** given Section 2's ML stance. What would a learned component add
  over the deterministic chain? Where would it help: markerless keypoints, candidate vetting in
  heavy clutter, a learned noise model.
- **If yes, specify the smallest useful experiment:**
  - the task (for example: a candidate patch is an LED or not; or keypoint heatmaps);
  - inputs: rendered crops with distortion, noise and MJPEG; domain randomisation over sun,
    ground, QE and PSF;
  - model size (CPU-trainable, under 1 M parameters);
  - data volume;
  - metrics against the deterministic baseline;
  - and **mandatory testing on real footage** (tomorrow's), because the earlier learned detector
    failed to transfer between scenes.
- **Keep PnP geometric.** Explain why pose regression end to end is a poor fit here (precision,
  no confidence measure, re-training whenever the layout or camera changes).

---

## 4. Also address (short)

- **USB versus MIPI CSI** for the flight camera. The Arducam USB OV9281's 100 FPS modes are MJPEG
  only; YUY2 is about 10 FPS at 1280x800. A CSI OV9281 on the Orin Nano would carry uncompressed
  10-bit mono (about 1 Gbit/s at 1280x800 and 100 FPS, inside a 2-lane CSI link).
  - Name candidate CSI modules and their driver status on JetPack, with sources.
  - Note which expose trigger and strobe (FSIN/STROBE) pins.
- **The cheapest single change** with the biggest payoff before more simulation. Candidates: the
  660/30 filter (about $12), RAW10 capture, the CSI camera, or a stronger LED drive.

---

## 5. Style

Plain language first, then the numbers. Use short sections, tables where you compare things, and a
checklist where the engineer must act. Give units on every number, and links for external facts.
Do not invent part numbers or specs: say "verify" when unsure.
