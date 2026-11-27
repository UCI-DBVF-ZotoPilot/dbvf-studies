# LED constellation vs AprilTag study: DONE (2026-11-18)

Repo: %USERPROFILE%\projects\dbvf_marker_compare (standalone git repo). The report is REPORT.md;
the full tables are in results/tables.md; figures are in figs/. Caches are in %TEMP%\marker-work.

## Verdict
Pursue the **940 nm LED constellation + 940 nm bandpass filter + blink ID**:
- 5 LEDs, about 200 mW/sr each;
- lens focused at 940 nm;
- lateral = bearing x rangefinder height;
- yaw from a 2-D similarity fit;
- ROI tracking on the Orin Nano.

Fallback if the payload can't be powered: **tag36h11 ≥ 30 cm**, pupil-apriltags, hamming 0, exposure
metered on the tag, matte laminate. Never use tag16h5 (false IDs). A hybrid (a tag on the same lid)
is cheap; whether the tag is visible through the 940 filter is untested.

## Key numbers (9.1 m)
- **Vision lateral p95:** LED 0.24 cm, tag 0.06 cm (bearing).
- **Yaw p95:** ~0.85° for both.
- **System budget, calibrated:** 4.0 cm 1σ / 8.0 cm 2σ. It is dominated by EKF attitude 0.2° and
  the mount, so it is the same for both options. 2σ reaches ±2 cm at about 2.3 m and ±5 cm at about
  5.7 m.
- **Uncalibrated:** 43 cm 2σ.
- **Tag robustness:** 0% on asphalt with default AE, 0% with a sun glint on the tag, 0% at optical
  blur σ ≥ 1.6 px. The LED (filtered) holds 92-100% on all grounds and glare conditions.
- **Blink ID (200 mW/sr):** 75-100% per 1.2 s window, 0 false IDs.
- **Compute (PC, one thread):** LED 10-25 ms full frame, pupil tag 50 ms. Orin Nano estimated 4-6x
  slower, so ROI tracking is needed.

## Status
Committed by the user as 32dc022 (signed), 2026-11-19. Working tree clean.

## Update 2026-11-19: unfiltered camera (REPORT section 11; section 1 rewritten)
- **Verdict:** unfiltered 660 nm LEDs at ≥ 50 mW/sr (the measured minimum at 9.1 m is 20), with
  per-candidate code gating K = 3 (mc/gating.py) and gyro-aided registration. Plus a 20 cm
  tag36h11 in the lid centre, with the LEDs outside it on black. Never put the LEDs in the tag's
  quiet zone: they vanish on clipped paper.
- **The 17% glint failure was an artefact of the old glint model** (15 fresh random glints per
  frame). With a realistic mix (static/flicker/drift), the old detector does 0.98 at 30 glints and
  collapses at 100-300 or sparkle (0.50/0.02/0.05). K = 3 holds 0.97-1.00 everywhere, with 0 wrong
  IDs and ≤ 1 false constellation in 2880 empty frames. K = 2 fails dense glints (0.46-0.49).
- **Wavelength:** 630/660/850 unfiltered are the same (QE only; 850 needs 1.6x). A 660 bandpass
  later gives 7-29x contrast (5 mW/sr → 0.99) but does NOT remove glints (they are sunlight; 3.7x
  brighter vs grass).
- **Final approach 1-3 m:** the 20 cm tag + LEDs-on-black lid has the best estimate available
  1.00 in all cases, including a sun glint on the tag; lateral ≤ 0.06 cm; PnP yaw ≤ 0.23°. The
  system budget (0.87/1.74/2.6 cm 2σ at 1/2/3 m) still dominates.
- Committed as daaa283 (signed) on 2026-11-19.

## Update 2026-11-19 (2): passive payloads (REPORT section 12; section 1 has a 4-option table)
- **Retro tape:** CONFIRMED for acquisition and pose at altitude, under conditions:
  diamond-grade (Type XI), 4 cm patches at the 5-point layout, ~10 W optical 850 nm in ±30° on
  the drone (12.5 W electrical blinking), known-phase ON-OFF gating (the drone knows when its
  light switched), exposure metered on the tape.
  - Detection 0.95-1.00 at 1-12 m; lateral p95 0.1-0.7 cm; yaw p95 1.0-1.7°.
  - Fails: 3 W in ±30° (cliff); Type I at ≥ 9 m; Type III/IV at 12 m; 2 cm patches at 12 m;
    ground-metered exposure on asphalt (tape clips); sun within ~5-10° of the anti-solar point
    (0 at 5°, 0.86 at 15°).
  - Water 0.85; 10 bright strays 0.55 (they crowd the labelling), with 0 false constellations.
  - ID from geometry: ≥ 542-2502 layouts, 0 decode errors.
- **Not the whole answer:** add a two-tone tag36h11 in the payload's END FACE (range about
  9 m for a 30 cm face; ~1° yaw; 0 wrong IDs). Wrapped-on-curve tags are unreliable (roll);
  same-colour relief fails (0-5%). The ring-code ID scheme reads 84-100% with 0 wrong.
- **Markerless CAD fit:** a plain upright cylinder has no yaw; one 4-6 cm feature gives 2.5-8°
  with flips beyond ~3-6 m. A lying cylinder with a 6 cm end handle is flip-free to 6 m
  (≤ 1.2°). Not reliable for ±2°.
- Arducam documents a strobe output and trigger mode for its OV9281 UVC cameras; the B0332 pinout
  is unconfirmed.
- Committed as 99f67ff (2026-11-19).
