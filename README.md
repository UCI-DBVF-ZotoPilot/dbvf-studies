# dbvf-studies: simulation studies and research for payload localization

These studies chose the beacon before any hardware existed. The marker comparison (LED
constellation, AprilTags, retroreflective tape, a tag built into the payload's CAD, markerless CAD
fitting) is kept as a frozen report with its results. New simulation work uses `led_sim/`, a plain
Mitsuba render with standard OpenCV/pandas processing. A literature report covers 6-DoF pose.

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
   board from [↗ dbvf-beacon: device/hardware](https://github.com/UCI-DBVF-ZotoPilot/dbvf-beacon/tree/main/device/hardware): figures 14-17 and tables exist, the write-up
   does not.
6. **A standard toolchain (2026-12-01).** The custom simulator was replaced by `led_sim/`: Mitsuba
   renders the board on sunlit ground through the OV9281's lens; OpenCV finds the dots and solves
   the pose. The old simulator is in commit [0b784ff](https://github.com/UCI-DBVF-ZotoPilot/dbvf-studies/tree/0b784ff).

## What we concluded (all modelled)

| Question | Answer | Where |
|---|---|---|
| LEDs or a printed tag? | LEDs: 97-100% detection at 30 ft in full sun with glints; tags fail on glare (0%) and blur | [§1](docs/marker_compare_report.md#1-answer-first-updated-2026-11-19-the-camera-stays-unfiltered), [§4](docs/marker_compare_report.md#4-results), [§11](docs/marker_compare_report.md#11-update-2026-11-19-unfiltered-camera) |
| Unfiltered camera? | Works with 660 nm LEDs at ≥ 50 mW/sr each and **K = 3** code gating: 0.97-1.00 detection, 0 wrong IDs; K = 2 fails dense glints (~0.47) | [§11](docs/marker_compare_report.md#11-update-2026-11-19-unfiltered-camera) |
| How precise? | Vision alone: < 1 cm lateral. The whole system (drone tilt error, camera mount): ~8 cm at 9 m, ±2 cm only below ~2.3 m. Calibration matters more than the marker. | [§5](docs/marker_compare_report.md#5-why-lateral-accuracy-is-a-system-problem-not-a-marker-problem), [§6](docs/marker_compare_report.md#6-system-error-budget) |
| Unpowered payload? | Diamond-grade retro tape, 4 cm patches, ~10 W of 850 nm light on the drone: 0.95-1.00 at 1-12 m. Fails with the sun almost directly behind the drone | [§12](docs/marker_compare_report.md#12-update-2026-11-19-2-passive-payloads) |
| Heading (yaw) without LEDs? | A flat two-tone tag in the payload's end face: ~1° yaw. Markerless shape fitting is not reliable for ±2° | [§12](docs/marker_compare_report.md#12-update-2026-11-19-2-passive-payloads), [pose research](docs/pose_research_report.md) |

## Quick start

```powershell
cd led_sim
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python simulate.py                     # ~1 min on a CPU; writes results\led_sim.csv
.\.venv\Scripts\python simulate.py --led-mw-sr 5 --heights 9,3
```

Per height it prints: blobs found, peak counts, contrast against the ground, centroid error, and
(once all five dots are separate) the PnP position error. Defaults: 50 mW/sr LEDs, ground at 30% of
full scale, 2 DN read noise.

## Layout

```
led_sim/
  scene.py         Mitsuba scene: ground, sun, 50 mm board with 5 LEDs, OV9281 thin-lens camera
  simulate.py      render, sensor model, blob detection and PnP (OpenCV), table (pandas)
  results/         led_sim.csv from the default run
marker_compare/    frozen record of the marker comparison: results/ (CSVs, tables) and figs/
docs/
  marker_compare_report.md            the full study (sections 1-12), with a summary at the top
  marker_compare_presentation_brief.md  the short version, for slides
  pose_research_report.md              6-DoF pose of a known cylinder: literature, yaw analysis, roadmap
  history/                             weekly summary, agent prompt, hand-over notes
```

Nothing here is bench-tested; assumed values are flagged ASSUMED in the reports.

## Next steps

1. Check the tape model against the real tape sample test (report §12 gives the predictions).
2. Add retroreflective tape to `led_sim/scene.py` (a retroreflective BSDF and a light at the camera).
3. Calibrate `led_sim` against bench data from the real OV9281.
