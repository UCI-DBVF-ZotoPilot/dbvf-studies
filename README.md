# dbvf-studies: simulation studies and research for payload localization

These studies chose the beacon before any hardware existed. A physically based simulator (sun,
real ground plates, optics, sensor noise, MJPEG, camera sway, glints) compares an LED
constellation, AprilTags, retroreflective tape, a tag built into the payload's CAD, and markerless
CAD fitting. Alongside it sit an LED optics bench and a literature report on 6-DoF pose.

**Where it fits:** these studies set the design of the beacon and the pose step (beacon → camera →
detector → **pose** → MAVLink → ArduPilot). The project overview, repo map and decisions are in
`dbvf-beacon`: [docs/overview.md](https://github.com/TEAM_ORG/dbvf-beacon/blob/main/docs/overview.md).
**Everything here is modelled**, except where a report says it used real footage.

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

## Status

| Done (modelled) | Work in progress |
|---|---|
| LED constellation vs AprilTag, filtered and unfiltered (§1-11) | §13: image-level test of the 50 mm PCB beacon (code, figures 14-17 and tables exist; no write-up yet) |
| Passive payloads: retro tape, CAD tag, markerless (§12) | `led_optics/`: early bench, not yet reviewed or tied to the report |
| Pose research report (52 references) | |

Nothing here is bench-tested. Assumed values (for example the OV9281's visible QE, glint statistics)
are flagged as ASSUMED in the reports.

## Next steps

1. Check the tape model against the real tape sample test (report §12 gives the predictions).
2. Finish §13 (PCB beacon descent) and write it up.
3. Calibrate the simulator against bench data from the real OV9281.
