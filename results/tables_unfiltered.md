### Code gating at 9.1 m: 630 nm, no filter, 200 mW/sr

Detected = share of LED transitions with a correct pose after the first one (steady state). Incl. warm-up = share of all transitions in the 1.2 s.

| Glints | Detector | Detected | grass | concrete | asphalt | Incl. warm-up | First valid pose ms (median / p90) | No pose in 1.2 s | Wrong poses per frame (payload) | ID in 1.2 s | Wrong IDs | False constellations per empty frame | Empty frames |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 30 glints (mixed) | old pair detector | 0.98 | 0.98 | 0.97 | 1.00 | 0.98 | 20 / 37 | 0.00 | 0.0003 | 0.88 | 0.0 | 0.0003 | 2880 |
| 30 glints (mixed) | K=1 (all blobs, no timing) | 1.00 | 0.99 | 0.99 | 1.00 | 1.00 | 20 / 37 | 0.00 | 0.0000 | 0.96 | 0.0 | 0.0000 | 2880 |
| 30 glints (mixed) | K=2 | 0.99 | 1.00 | 0.98 | 1.00 | 0.97 | 40 / 100 | 0.00 | 0.0000 | 0.96 | 0.0 | 0.0000 | 2880 |
| 30 glints (mixed) | K=3 | 0.98 | 1.00 | 0.95 | 1.00 | 0.93 | 70 / 137 | 0.00 | 0.0000 | 0.96 | 0.0 | 0.0000 | 2880 |
| 30 glints (mixed) | K=4 | 0.98 | 1.00 | 0.93 | 1.00 | 0.89 | 120 / 220 | 0.00 | 0.0000 | 0.96 | 0.0 | 0.0000 | 2880 |
| 100 glints (mixed) | old pair detector | 0.50 | 0.49 | 0.20 | 0.80 | 0.47 | 75 / 394 | 0.08 | 0.0024 | 0.17 | 0.0 | 0.0010 | 2880 |
| 100 glints (mixed) | K=1 (all blobs, no timing) | 0.30 | 0.20 | 0.25 | 0.44 | 0.26 | 155 / 485 | 0.08 | 0.0007 | 0.92 | 0.0 | 0.0003 | 2880 |
| 100 glints (mixed) | K=2 | 0.99 | 0.98 | 0.98 | 1.00 | 0.96 | 75 / 107 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0000 | 2880 |
| 100 glints (mixed) | K=3 | 1.00 | 1.00 | 0.99 | 1.00 | 0.94 | 110 / 177 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0000 | 2880 |
| 100 glints (mixed) | K=4 | 0.99 | 1.00 | 0.98 | 1.00 | 0.91 | 145 / 217 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0000 | 2880 |
| 300 glints (mixed) | old pair detector | 0.02 | 0.00 | 0.00 | 0.05 | 0.01 | 800 / 896 | 0.88 | 0.0038 | 0.00 | 0.0 | 0.0031 | 2880 |
| 300 glints (mixed) | K=1 (all blobs, no timing) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - / - | 1.00 | 0.0003 | 0.00 | 0.0 | 0.0000 | 2880 |
| 300 glints (mixed) | K=2 | 0.49 | 0.53 | 0.37 | 0.57 | 0.45 | 100 / 190 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0000 | 2880 |
| 300 glints (mixed) | K=3 | 0.97 | 0.95 | 0.98 | 0.98 | 0.92 | 95 / 157 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0003 | 2880 |
| 300 glints (mixed) | K=4 | 0.98 | 0.94 | 0.99 | 1.00 | 0.90 | 130 / 197 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0000 | 2880 |
| 100 sparkle glints (all flicker) | old pair detector | 0.05 | 0.04 | 0.01 | 0.10 | 0.04 | 195 / 639 | 0.50 | 0.0059 | 0.00 | 0.0 | 0.0052 | 2880 |
| 100 sparkle glints (all flicker) | K=1 (all blobs, no timing) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - / - | 1.00 | 0.0007 | 0.00 | 0.0 | 0.0010 | 2880 |
| 100 sparkle glints (all flicker) | K=2 | 0.46 | 0.51 | 0.31 | 0.56 | 0.43 | 90 / 308 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0000 | 2880 |
| 100 sparkle glints (all flicker) | K=3 | 0.99 | 1.00 | 0.98 | 1.00 | 0.93 | 100 / 147 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0000 | 2880 |
| 100 sparkle glints (all flicker) | K=4 | 1.00 | 1.00 | 0.99 | 1.00 | 0.91 | 125 / 197 | 0.00 | 0.0000 | 1.00 | 0.0 | 0.0000 | 2880 |

Zero false constellations in N empty frames means a 95% upper bound of 3/N per frame.


### LED wavelength, 200 mW/sr, gated with K=3, 30 glints

| LED | Altitude m | Detected | grass | concrete | asphalt | ID in 1.2 s | First pose ms (median) | Lateral p95 cm (bearing) | Yaw p95 deg |
|---|---|---|---|---|---|---|---|---|---|
| 630 nm, no filter | 6 | 0.98 | 1.00 | 0.95 | 1.00 | 1.00 | 85 | 0.11 | 1.16 |
| 630 nm, no filter | 9.144 | 0.98 | 1.00 | 0.95 | 1.00 | 0.96 | 70 | 0.19 | 1.46 |
| 630 nm, no filter | 12 | 0.96 | 1.00 | 0.90 | 0.99 | 0.92 | 80 | 0.29 | 1.50 |
| 660 nm, no filter | 6 | 0.97 | 1.00 | 0.90 | 1.00 | 0.92 | 90 | 0.12 | 1.14 |
| 660 nm, no filter | 9.144 | 0.98 | 1.00 | 0.95 | 1.00 | 1.00 | 70 | 0.17 | 1.16 |
| 660 nm, no filter | 12 | 0.97 | 1.00 | 0.90 | 1.00 | 0.96 | 90 | 0.26 | 1.14 |
| 850 nm, no filter | 6 | 0.97 | 1.00 | 0.92 | 1.00 | 1.00 | 80 | 0.13 | 1.67 |
| 850 nm, no filter | 9.144 | 0.91 | 1.00 | 0.74 | 1.00 | 0.88 | 80 | 0.19 | 0.99 |
| 850 nm, no filter | 12 | 0.98 | 1.00 | 0.94 | 1.00 | 0.96 | 85 | 0.27 | 1.45 |
| 660 nm + 660 bandpass | 6 | 0.94 | 1.00 | 0.83 | 1.00 | 0.92 | 80 | 0.11 | 1.10 |
| 660 nm + 660 bandpass | 9.144 | 0.97 | 1.00 | 0.92 | 1.00 | 0.92 | 80 | 0.15 | 1.19 |
| 660 nm + 660 bandpass | 12 | 0.96 | 1.00 | 0.88 | 1.00 | 0.92 | 75 | 0.22 | 1.20 |


### LED power at 9.1 m, unfiltered, gated with K=3, 30 glints

| LED | mW/sr | Detected after lock (pooled) | Detected (worst ground) | ID in 1.2 s (pooled) | ID (worst ground) | Lateral p95 cm | Yaw p95 deg | Meets >= 0.95 and >= 0.80 |
|---|---|---|---|---|---|---|---|---|
| 630 nm, no filter | 5 | 0.33 | 0.00 | 0.33 | 0.00 | 0.21 | 2.39 | no |
| 630 nm, no filter | 10 | 0.93 | 0.84 | 1.00 | 1.00 | 0.25 | 1.76 | no |
| 630 nm, no filter | 20 | 0.98 | 0.94 | 0.96 | 0.88 | 0.20 | 1.00 | yes |
| 630 nm, no filter | 50 | 1.00 | 0.99 | 1.00 | 1.00 | 0.19 | 1.67 | yes |
| 630 nm, no filter | 100 | 0.98 | 0.95 | 1.00 | 1.00 | 0.19 | 0.97 | yes |
| 630 nm, no filter | 200 | 0.98 | 0.95 | 0.96 | 0.88 | 0.19 | 1.46 | yes |
| 660 nm, no filter | 5 | 0.33 | 0.00 | 0.33 | 0.00 | 0.23 | 0.95 | no |
| 660 nm, no filter | 10 | 0.94 | 0.89 | 1.00 | 1.00 | 0.24 | 1.14 | no |
| 660 nm, no filter | 20 | 0.98 | 0.94 | 0.96 | 0.88 | 0.21 | 1.21 | yes |
| 660 nm, no filter | 50 | 0.98 | 0.95 | 0.96 | 0.88 | 0.21 | 1.33 | yes |
| 660 nm, no filter | 100 | 0.97 | 0.90 | 1.00 | 1.00 | 0.20 | 1.09 | yes |
| 660 nm, no filter | 200 | 0.98 | 0.95 | 1.00 | 1.00 | 0.17 | 1.16 | yes |

Smallest power meeting both (pooled over grounds): 630 nm, no filter: 20 mW/sr, 660 nm, no filter: 20 mW/sr


### Same beacons + a 660 nm bandpass later (9.1 m, gated K=3)

| mW/sr | Glints | Detected, filter (pooled) | Detected, filter (worst ground) | ID, filter | Detected, no filter | ID, no filter |
|---|---|---|---|---|---|---|
| 1 | 30 | 0.84 | 0.53 | 1.00 | not run | - |
| 2 | 30 | 0.93 | 0.79 | 1.00 | not run | - |
| 5 | 30 | 0.99 | 0.96 | 1.00 | 0.33 | 0.33 |
| 10 | 30 | 0.99 | 0.96 | 1.00 | 0.94 | 1.00 |
| 200 | 300 | 0.98 | 0.94 | 1.00 | 0.97 | 1.00 |

'No filter' at 300 glints is the 630 nm row of the gating table (same 200 mW/sr).


### Final approach (1-3 m): LEDs, tag36h11 30 cm, both; 30 glints

| Exposure | Factor | Setup | Altitude m | Detected | grass | concrete | asphalt | Lateral p95 cm (bearing) | Yaw p95 deg (similarity) | Yaw p95 deg (PnP) |
|---|---|---|---|---|---|---|---|---|---|---|
| ground at 30% FS | baseline | LEDs alone (black lid) | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.029 | 1.16 | 0.08 |
| ground at 30% FS | baseline | LEDs alone (black lid) | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.037 | 0.94 | 0.14 |
| ground at 30% FS | baseline | LEDs alone (black lid) | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.055 | 0.81 | 0.23 |
| ground at 30% FS | baseline | tag alone (grey lid) | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.013 | 0.76 | 0.03 |
| ground at 30% FS | baseline | tag alone (grey lid) | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.015 | 1.04 | 0.07 |
| ground at 30% FS | baseline | tag alone (grey lid) | 3 | 0.97 | 0.96 | 0.96 | 1.00 | 0.020 | 0.88 | 0.11 |
| ground at 30% FS | baseline | hybrid lid, LEDs only | 1 | 0.64 | 0.80 | 1.00 | 0.12 | 0.064 | 0.88 | 0.14 |
| ground at 30% FS | baseline | hybrid lid, LEDs only | 2 | 0.25 | 0.00 | 0.76 | 0.00 | 0.082 | 0.59 | 0.40 |
| ground at 30% FS | baseline | hybrid lid, LEDs only | 3 | 0.11 | 0.00 | 0.32 | 0.00 | 0.358 | 0.35 | 3.33 |
| ground at 30% FS | baseline | hybrid lid, tag only | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.007 | 0.96 | 0.02 |
| ground at 30% FS | baseline | hybrid lid, tag only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.015 | 0.74 | 0.06 |
| ground at 30% FS | baseline | hybrid lid, tag only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.022 | 0.94 | 0.09 |
| ground at 30% FS | baseline | hybrid lid, joint fit | 1 | 0.64 | 0.80 | 1.00 | 0.12 | 0.036 | 0.92 | 0.09 |
| ground at 30% FS | baseline | hybrid lid, joint fit | 2 | 0.25 | 0.00 | 0.76 | 0.00 | 0.047 | 0.60 | 0.25 |
| ground at 30% FS | baseline | hybrid lid, joint fit | 3 | 0.11 | 0.00 | 0.32 | 0.00 | 0.236 | 0.37 | 2.45 |
| ground at 30% FS | baseline | hybrid lid, best available | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.007 | 0.96 | 0.02 |
| ground at 30% FS | baseline | hybrid lid, best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.015 | 0.74 | 0.06 |
| ground at 30% FS | baseline | hybrid lid, best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.022 | 0.94 | 0.09 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: LEDs only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.029 | 1.05 | 0.06 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: LEDs only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.034 | 1.00 | 0.13 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: LEDs only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.051 | 1.13 | 0.20 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: tag only | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.011 | 1.13 | 0.05 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: tag only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.013 | 0.96 | 0.08 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: tag only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.017 | 1.13 | 0.19 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: joint fit | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.022 | 1.08 | 0.07 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: joint fit | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.026 | 0.99 | 0.12 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: joint fit | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.028 | 1.15 | 0.15 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: best available | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.012 | 1.13 | 0.05 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.013 | 0.96 | 0.08 |
| ground at 30% FS | baseline | 20 cm tag + LEDs on black: best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.017 | 1.13 | 0.19 |
| ground at 30% FS | tag_glint | tag alone (grey lid) | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | tag alone (grey lid) | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | tag alone (grey lid) | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | hybrid lid, LEDs only | 1 | 0.64 | 0.88 | 0.96 | 0.08 | 0.082 | 1.02 | 0.17 |
| ground at 30% FS | tag_glint | hybrid lid, LEDs only | 2 | 0.09 | 0.00 | 0.28 | 0.00 | 0.282 | 0.92 | 1.45 |
| ground at 30% FS | tag_glint | hybrid lid, LEDs only | 3 | 0.08 | 0.00 | 0.24 | 0.00 | 0.388 | 1.94 | 0.87 |
| ground at 30% FS | tag_glint | hybrid lid, tag only | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | hybrid lid, tag only | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | hybrid lid, tag only | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | hybrid lid, joint fit | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | hybrid lid, joint fit | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | hybrid lid, joint fit | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | hybrid lid, best available | 1 | 0.64 | 0.88 | 0.96 | 0.08 | 0.082 | 1.02 | 0.17 |
| ground at 30% FS | tag_glint | hybrid lid, best available | 2 | 0.09 | 0.00 | 0.28 | 0.00 | 0.282 | 0.92 | 1.45 |
| ground at 30% FS | tag_glint | hybrid lid, best available | 3 | 0.08 | 0.00 | 0.24 | 0.00 | 0.388 | 1.94 | 0.87 |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: LEDs only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.027 | 1.08 | 0.07 |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: LEDs only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.035 | 0.61 | 0.16 |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: LEDs only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.055 | 1.08 | 0.23 |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: tag only | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: tag only | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: tag only | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: joint fit | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: joint fit | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: joint fit | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: best available | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.027 | 1.08 | 0.07 |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.035 | 0.61 | 0.16 |
| ground at 30% FS | tag_glint | 20 cm tag + LEDs on black: best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.055 | 1.08 | 0.23 |
| ground at 30% FS | blur4 | LEDs alone (black lid) | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.045 | 0.75 | 0.08 |
| ground at 30% FS | blur4 | LEDs alone (black lid) | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.063 | 0.99 | 0.18 |
| ground at 30% FS | blur4 | LEDs alone (black lid) | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.078 | 0.60 | 0.22 |
| ground at 30% FS | blur4 | tag alone (grey lid) | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.057 | 0.85 | 0.14 |
| ground at 30% FS | blur4 | tag alone (grey lid) | 2 | 0.99 | 0.96 | 1.00 | 1.00 | 0.062 | 1.00 | 0.27 |
| ground at 30% FS | blur4 | tag alone (grey lid) | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.081 | 1.02 | 0.76 |
| ground at 30% FS | blur4 | hybrid lid, LEDs only | 1 | 0.59 | 0.80 | 0.96 | 0.00 | 0.201 | 1.25 | 0.33 |
| ground at 30% FS | blur4 | hybrid lid, LEDs only | 2 | 0.11 | 0.00 | 0.32 | 0.00 | 0.109 | 0.32 | 0.23 |
| ground at 30% FS | blur4 | hybrid lid, LEDs only | 3 | 0.09 | 0.00 | 0.28 | 0.00 | 0.688 | 2.17 | 2.47 |
| ground at 30% FS | blur4 | hybrid lid, tag only | 1 | 0.97 | 1.00 | 0.96 | 0.96 | 0.074 | 0.99 | 0.11 |
| ground at 30% FS | blur4 | hybrid lid, tag only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.059 | 1.03 | 0.28 |
| ground at 30% FS | blur4 | hybrid lid, tag only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.051 | 0.72 | 0.49 |
| ground at 30% FS | blur4 | hybrid lid, joint fit | 1 | 0.57 | 0.80 | 0.92 | 0.00 | 0.094 | 1.14 | 0.19 |
| ground at 30% FS | blur4 | hybrid lid, joint fit | 2 | 0.11 | 0.00 | 0.32 | 0.00 | 0.074 | 0.34 | 0.14 |
| ground at 30% FS | blur4 | hybrid lid, joint fit | 3 | 0.09 | 0.00 | 0.28 | 0.00 | 0.324 | 1.51 | 1.34 |
| ground at 30% FS | blur4 | hybrid lid, best available | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.077 | 1.09 | 0.12 |
| ground at 30% FS | blur4 | hybrid lid, best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.059 | 1.03 | 0.28 |
| ground at 30% FS | blur4 | hybrid lid, best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.051 | 0.72 | 0.49 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: LEDs only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.035 | 0.96 | 0.08 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: LEDs only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.059 | 0.85 | 0.19 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: LEDs only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.078 | 0.95 | 0.22 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: tag only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.052 | 0.94 | 0.23 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: tag only | 2 | 0.97 | 1.00 | 0.96 | 0.96 | 0.049 | 0.94 | 0.37 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: tag only | 3 | 0.96 | 0.96 | 1.00 | 0.92 | 0.047 | 0.94 | 0.57 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: joint fit | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.032 | 0.94 | 0.11 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: joint fit | 2 | 0.97 | 1.00 | 0.96 | 0.96 | 0.058 | 0.86 | 0.23 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: joint fit | 3 | 0.91 | 0.92 | 1.00 | 0.80 | 0.064 | 0.87 | 0.26 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: best available | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.052 | 0.94 | 0.23 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.049 | 0.93 | 0.36 |
| ground at 30% FS | blur4 | 20 cm tag + LEDs on black: best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.051 | 0.93 | 0.56 |
| tag-metered (paper at 70% FS) | baseline | LEDs alone (black lid) | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.032 | 0.94 | 0.07 |
| tag-metered (paper at 70% FS) | baseline | LEDs alone (black lid) | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.045 | 0.92 | 0.17 |
| tag-metered (paper at 70% FS) | baseline | LEDs alone (black lid) | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.046 | 1.03 | 0.14 |
| tag-metered (paper at 70% FS) | baseline | tag alone (grey lid) | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.008 | 0.89 | 0.02 |
| tag-metered (paper at 70% FS) | baseline | tag alone (grey lid) | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.015 | 0.75 | 0.06 |
| tag-metered (paper at 70% FS) | baseline | tag alone (grey lid) | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.016 | 0.97 | 0.10 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, LEDs only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.055 | 0.86 | 0.15 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, LEDs only | 2 | 0.83 | 0.84 | 0.72 | 0.92 | 0.334 | 0.93 | 1.13 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, LEDs only | 3 | 0.91 | 0.92 | 0.84 | 0.96 | 0.404 | 0.95 | 1.09 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, tag only | 1 | 0.99 | 1.00 | 0.96 | 1.00 | 0.005 | 0.87 | 0.02 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, tag only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.012 | 0.77 | 0.05 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, tag only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.027 | 0.89 | 0.10 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, joint fit | 1 | 0.99 | 1.00 | 0.96 | 1.00 | 0.031 | 0.87 | 0.09 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, joint fit | 2 | 0.83 | 0.84 | 0.72 | 0.92 | 0.156 | 0.77 | 0.50 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, joint fit | 3 | 0.91 | 0.92 | 0.84 | 0.96 | 0.113 | 0.80 | 0.50 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, best available | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.006 | 0.86 | 0.02 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.012 | 0.77 | 0.05 |
| tag-metered (paper at 70% FS) | baseline | hybrid lid, best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.027 | 0.89 | 0.10 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: LEDs only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.032 | 0.67 | 0.09 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: LEDs only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.054 | 0.78 | 0.17 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: LEDs only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.042 | 1.01 | 0.17 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: tag only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.010 | 0.64 | 0.04 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: tag only | 2 | 0.97 | 0.96 | 0.96 | 1.00 | 0.011 | 0.85 | 0.10 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: tag only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.014 | 0.97 | 0.14 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: joint fit | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.017 | 0.67 | 0.08 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: joint fit | 2 | 0.97 | 0.96 | 0.96 | 1.00 | 0.025 | 0.80 | 0.11 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: joint fit | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.023 | 1.03 | 0.13 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: best available | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.010 | 0.64 | 0.04 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.013 | 0.85 | 0.11 |
| tag-metered (paper at 70% FS) | baseline | 20 cm tag + LEDs on black: best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.014 | 0.97 | 0.14 |
| tag-metered (paper at 70% FS) | tag_glint | tag alone (grey lid) | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | tag alone (grey lid) | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | tag alone (grey lid) | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, LEDs only | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.071 | 0.99 | 0.12 |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, LEDs only | 2 | 0.83 | 0.84 | 0.76 | 0.88 | 0.394 | 1.41 | 1.60 |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, LEDs only | 3 | 0.76 | 0.92 | 0.56 | 0.80 | 0.374 | 1.14 | 1.08 |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, tag only | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, tag only | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, tag only | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, joint fit | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, joint fit | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, joint fit | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, best available | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.071 | 0.99 | 0.12 |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, best available | 2 | 0.83 | 0.84 | 0.76 | 0.88 | 0.394 | 1.41 | 1.60 |
| tag-metered (paper at 70% FS) | tag_glint | hybrid lid, best available | 3 | 0.76 | 0.92 | 0.56 | 0.80 | 0.374 | 1.14 | 1.08 |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: LEDs only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.034 | 0.73 | 0.07 |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: LEDs only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.049 | 0.98 | 0.15 |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: LEDs only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.051 | 1.00 | 0.22 |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: tag only | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: tag only | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: tag only | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: joint fit | 1 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: joint fit | 2 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: joint fit | 3 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: best available | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.034 | 0.73 | 0.07 |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.049 | 0.98 | 0.15 |
| tag-metered (paper at 70% FS) | tag_glint | 20 cm tag + LEDs on black: best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.051 | 1.00 | 0.22 |
| tag-metered (paper at 70% FS) | blur4 | LEDs alone (black lid) | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.043 | 1.00 | 0.10 |
| tag-metered (paper at 70% FS) | blur4 | LEDs alone (black lid) | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.056 | 0.68 | 0.11 |
| tag-metered (paper at 70% FS) | blur4 | LEDs alone (black lid) | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.081 | 0.72 | 0.27 |
| tag-metered (paper at 70% FS) | blur4 | tag alone (grey lid) | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.015 | 0.69 | 0.04 |
| tag-metered (paper at 70% FS) | blur4 | tag alone (grey lid) | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.030 | 0.93 | 0.07 |
| tag-metered (paper at 70% FS) | blur4 | tag alone (grey lid) | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.047 | 0.71 | 0.12 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, LEDs only | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.057 | 1.22 | 0.15 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, LEDs only | 2 | 0.68 | 0.96 | 0.48 | 0.60 | 0.194 | 1.04 | 0.96 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, LEDs only | 3 | 0.83 | 0.96 | 0.60 | 0.92 | 0.340 | 0.94 | 1.88 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, tag only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.015 | 1.03 | 0.03 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, tag only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.032 | 0.76 | 0.07 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, tag only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.043 | 0.79 | 0.12 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, joint fit | 1 | 0.99 | 1.00 | 1.00 | 0.96 | 0.031 | 1.13 | 0.09 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, joint fit | 2 | 0.68 | 0.96 | 0.48 | 0.60 | 0.104 | 0.88 | 0.52 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, joint fit | 3 | 0.83 | 0.96 | 0.60 | 0.92 | 0.180 | 0.83 | 0.34 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, best available | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.015 | 1.03 | 0.03 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.032 | 0.76 | 0.07 |
| tag-metered (paper at 70% FS) | blur4 | hybrid lid, best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.043 | 0.79 | 0.12 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: LEDs only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.046 | 0.77 | 0.11 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: LEDs only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.064 | 0.89 | 0.18 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: LEDs only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.076 | 1.05 | 0.22 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: tag only | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.016 | 0.79 | 0.04 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: tag only | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.033 | 0.85 | 0.11 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: tag only | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.049 | 1.02 | 0.23 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: joint fit | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.027 | 0.76 | 0.09 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: joint fit | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.043 | 0.89 | 0.14 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: joint fit | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.055 | 1.08 | 0.17 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: best available | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.016 | 0.79 | 0.04 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: best available | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 0.033 | 0.85 | 0.11 |
| tag-metered (paper at 70% FS) | blur4 | 20 cm tag + LEDs on black: best available | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 0.049 | 1.02 | 0.23 |


### Hybrid lids: tag found with the LEDs lit (ON frame) vs dark (OFF frame), 1-3 m pooled

| Lid | Exposure | Factor | Tag found, LEDs on | Tag found, LEDs off |
|---|---|---|---|---|
| LEDs in quiet zone | ground at 30% FS | baseline | 1.00 | 0.99 |
| LEDs in quiet zone | ground at 30% FS | tag_glint | 0.00 | 0.00 |
| LEDs in quiet zone | ground at 30% FS | blur4 | 0.99 | 0.99 |
| LEDs in quiet zone | tag-metered | baseline | 1.00 | 1.00 |
| LEDs in quiet zone | tag-metered | tag_glint | 0.00 | 0.00 |
| LEDs in quiet zone | tag-metered | blur4 | 1.00 | 1.00 |
| 20 cm tag + LEDs on black | ground at 30% FS | baseline | 1.00 | 0.99 |
| 20 cm tag + LEDs on black | ground at 30% FS | tag_glint | 0.00 | 0.00 |
| 20 cm tag + LEDs on black | ground at 30% FS | blur4 | 0.96 | 0.97 |
| 20 cm tag + LEDs on black | tag-metered | baseline | 0.99 | 0.99 |
| 20 cm tag + LEDs on black | tag-metered | tag_glint | 0.00 | 0.00 |
| 20 cm tag + LEDs on black | tag-metered | blur4 | 1.00 | 1.00 |
