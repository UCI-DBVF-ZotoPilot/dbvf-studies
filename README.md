# dbvf-studies: simulation studies and research for payload localization

These studies chose the beacon before any hardware existed. A physically based simulator (sun,
real ground plates, optics, sensor noise, MJPEG, camera sway, glints) compares an LED
constellation, AprilTags, retroreflective tape, a tag built into the payload's CAD, and markerless
CAD fitting. Alongside it sit an LED optics bench and a literature report on 6-DoF pose.

## Purpose of this work 
These studies set the design of the beacon and the pose step (beacon -> camera -> 
detector -> **pose (this)** → MAVLink → ArduPilot). Project overview and decisions:
[↗ dbvf-beacon: overview](https://github.com/UCI-DBVF-ZotoPilot/dbvf-beacon/blob/main/docs/overview.md).

**Everything here is A MODEL**, except where a report says it used real footage.

## How the study evolved

1. **LEDs vs printed tags (2026-11-18).** It started by assuming a 940 nm filter on the camera.
   Blinking LEDs won on robustness: one sun glint on a printed tag drops it to 0%, while the
   filtered LEDs held 92-100% on every ground. ([report §1b](docs/marker_compare_report.md#1b-original-answer-2026-11-18-assumes-a-940-nm-bandpass-on-the-camera))
2. **Then the camera had to stay unfiltered (2026-11-19).** Without a filter, sun glints look like
   LEDs, so the detector gained **code gating**: a spot is trusted only after three blink steps in
   a row match the beacon's code. The LED colour mattered little, so we picked 660 nm red, which
   keeps a matching filter as a later option. ([§11](docs/marker_compare_report.md#11-update-2026-11-19-unfiltered-camera))
3. **What if the payload has no power? (2026-11-19).** Passive options were tested next:
   retroreflective tape lit from the drone, a tag built into the payload's CAD, and fitting the
   payload's 3-D shape with no marker. ([§12](docs/marker_compare_report.md#12-update-2026-11-19-2-passive-payloads))
4. **Yaw on a cylinder (2026-11-19).** A literature study asked how to get the payload's heading
   from its known shape, and why a plain upright cylinder can't give one.
   ([pose research](docs/pose_research_report.md))
5. **The compact 50 mm PCB beacon (2026-11-20, in progress).** An image-level test of the beacon
   board from [↗ dbvf-beacon: device/hardware](https://github.com/UCI-DBVF-ZotoPilot/dbvf-beacon/tree/main/device/hardware): code, figures 14-17 and tables exist, the write-up
   does not yet. `led_optics/` is an early optics bench for the same board.

## What we concluded (all modelled)

| Question | Answer | Where |
|---|---|---|
| LEDs or a printed tag? | LEDs: 97-100% detection at 30 ft in full sun with glints; tags fail on glare (0%) and blur | [§1](docs/marker_compare_report.md#1-answer-first-updated-2026-11-19-the-camera-stays-unfiltered), [§4](docs/marker_compare_report.md#4-results), [§11](docs/marker_compare_report.md#11-update-2026-11-19-unfiltered-camera) |
| Unfiltered camera? | Works with 660 nm LEDs at ≥ 50 mW/sr each and **K = 3** code gating: 0.97-1.00 detection, 0 wrong IDs; K = 2 fails dense glints (~0.47) | [§11](docs/marker_compare_report.md#11-update-2026-11-19-unfiltered-camera) |
| How precise? | Vision alone: < 1 cm lateral. The whole system (drone tilt error, camera mount): ~8 cm at 9 m, ±2 cm only below ~2.3 m. Calibration matters more than the marker. | [§5](docs/marker_compare_report.md#5-why-lateral-accuracy-is-a-system-problem-not-a-marker-problem), [§6](docs/marker_compare_report.md#6-system-error-budget) |
| Unpowered payload? | Diamond-grade retro tape, 4 cm patches, ~10 W of 850 nm light on the drone: 0.95-1.00 at 1-12 m. Fails with the sun almost directly behind the drone | [§12](docs/marker_compare_report.md#12-update-2026-11-19-2-passive-payloads) |
| Heading (yaw) without LEDs? | A flat two-tone tag in the payload's end face: ~1° yaw. Markerless shape fitting is not reliable for ±2° | [§12](docs/marker_compare_report.md#12-update-2026-11-19-2-passive-payloads), [pose research](docs/pose_research_report.md) |

## Quick start

Each study has its own virtual environment (different Python and dependencies).

```powershell
# Marker comparison: Python 3.11 (pupil-apriltags had no 3.14 wheel when this was set up)
cd marker_compare
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m experiments.smoke                  # quick end-to-end check
.\.venv\Scripts\python -m experiments.diagram_beacon         # redraws figs/fig16-17
```

Full sweeps take minutes to hours and need background plates (`experiments/extract_backgrounds.py`,
cached in `%TEMP%\marker-work`). Every command is in the report's *Reproduce* sections.

```powershell
# LED optics bench (Python 3.14, Mitsuba 3)
cd led_optics
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python one_led_bench.py --preview results\one-led-preview.png
.\.venv\Scripts\python beacon_geometry.py
```

## Layout

```
marker_compare/
  mc/              simulator: camera, scene radiometry, markers, detector, code gating, retro tape, cylinder, PCB beacon
  experiments/     one script per study (sweep, blink, unfiltered, hybrid, retro, cadtag, cadmodel, beacon, ...)
  results/         per-trial CSVs and markdown tables (small, committed)
  figs/            report figures
led_optics/        bare LED vs recessed opening (Mitsuba); beacon pose generator for synthetic fixtures
docs/
  marker_compare_report.md            the full study (sections 1-12), with a summary at the top
  marker_compare_presentation_brief.md  the short version, for slides
  pose_research_report.md              6-DoF pose of a known cylinder: literature, yaw analysis, roadmap
  history/                             weekly summary, agent prompt, hand-over notes
```

Nothing here is bench-tested; assumed values are flagged ASSUMED in the reports.

## Next steps

1. Check the tape model against the real tape sample test (report §12 gives the predictions).
2. Finish §13 (PCB beacon descent) and write it up.
3. Calibrate the simulator against bench data from the real OV9281.
