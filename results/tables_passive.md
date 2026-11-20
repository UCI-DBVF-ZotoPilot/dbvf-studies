### Retro patch signal / sunlit grass while lit (850 nm, ring 2 cm from the lens; ASSUMED R_A)

| Tape grade | Illuminator (optical) | 1 m | 3 m | 6 m | 9.1 m | 12 m |
|---|---|---|---|---|---|---|
| XI (diamond grade, prismatic) | 3 W, +/-20 deg | 5.21 | 5.28 | 2.68 | 1.44 | 0.94 |
| XI (diamond grade, prismatic) | 10 W, +/-30 deg | 7.82 | 7.93 | 4.02 | 2.15 | 1.41 |
| XI (diamond grade, prismatic) | 20 W, +/-30 deg | 15.64 | 15.86 | 8.05 | 4.31 | 2.81 |
| III/IV (high-intensity prismatic) | 3 W, +/-20 deg | 2.96 | 3.50 | 1.66 | 0.87 | 0.56 |
| III/IV (high-intensity prismatic) | 10 W, +/-30 deg | 4.45 | 5.26 | 2.49 | 1.31 | 0.85 |
| III/IV (high-intensity prismatic) | 20 W, +/-30 deg | 8.89 | 10.52 | 4.99 | 2.62 | 1.69 |
| I (engineering, glass bead) | 3 W, +/-20 deg | 1.28 | 0.70 | 0.32 | 0.15 | 0.09 |
| I (engineering, glass bead) | 10 W, +/-30 deg | 1.93 | 1.04 | 0.48 | 0.22 | 0.14 |
| I (engineering, glass bead) | 20 W, +/-30 deg | 3.85 | 2.09 | 0.96 | 0.45 | 0.27 |

Observation angle atan(0.02 / h): 1.15 deg at 1 m, 0.13 deg at 9.1 m. Concrete: x0.61, asphalt: x2.3 (the ground's own brightness). Red 630 nm: x1.56 (QE); white: x1.53.


### Observation angle and diamond-grade R_A (cd/lx/m^2) against light-to-lens offset

| Offset | 1 m | 3 m | 6 m | 9.1 m | 12 m |
|---|---|---|---|---|---|
| 1 cm | 0.57 deg / 161 | 0.19 deg / 594 | 0.10 deg / 830 | 0.06 deg / 830 | 0.05 deg / 830 |
| 2 cm | 1.15 deg / 32 | 0.38 deg / 293 | 0.19 deg / 594 | 0.13 deg / 739 | 0.10 deg / 830 |
| 3 cm | 1.72 deg / 12 | 0.57 deg / 161 | 0.29 deg / 397 | 0.19 deg / 599 | 0.14 deg / 689 |


### Sun behind the drone: tape lit by the sun alone, signal / grass (sun 80 deg high)

| Sun-to-camera angle at the patch (deg) | XI (diamond grade, prismatic) | III/IV (high-intensity prismatic) | I (engineering, glass bead) |
|---|---|---|---|
| 2 | 150.2 | 93.9 | 56.3 |
| 5 | 18.8 | 18.8 | 9.4 |
| 10 | 4.7 | 4.7 | 2.3 |
| 15 | 2.1 | 2.1 | 1.0 |
| 20 | 1.2 | 1.2 | 0.6 |
| 30 | 0.5 | 0.5 | 0.3 |

A 0.5 m drone shadows the exact anti-sun point out to 1.6 deg at 9.1 m and 4.8 deg at 3 m. With the camera looking straight down, the angle is at least 90 deg minus the sun's elevation minus the payload's off-axis angle (up to ~18 deg).


### Illuminator: electrical power and a first eye-safety estimate (+/-30 deg beam)

| Optical W | Colour | Electrical W, continuous | ... code blink (50%) | ... strobe-synced (1%) | IR-A cornea limit distance m (continuous) | ... (50% duty) | Irradiance at 9.1 m, W/m^2 |
|---|---|---|---|---|---|---|---|
| 1 | 850 nm | 2.5 | 1.2 | 0.03 | 0.11 | 0.08 | 0.014 |
| 1 | white | 2.5 | 1.2 | 0.03 | 0.11 | 0.08 | 0.014 |
| 3 | 850 nm | 7.5 | 3.8 | 0.07 | 0.19 | 0.13 | 0.043 |
| 3 | white | 7.5 | 3.8 | 0.07 | 0.19 | 0.13 | 0.043 |
| 10 | 850 nm | 25.0 | 12.5 | 0.25 | 0.34 | 0.24 | 0.142 |
| 10 | white | 25.0 | 12.5 | 0.25 | 0.34 | 0.24 | 0.142 |
| 20 | 850 nm | 50.0 | 25.0 | 0.50 | 0.49 | 0.34 | 0.284 |
| 20 | white | 50.0 | 25.0 | 0.50 | 0.49 | 0.34 | 0.284 |

Wall-plug efficiency ASSUMED 40% (850 nm, white). Strobe-synced = light only during the exposure (0.1-0.2 ms of each 10 ms frame, every other frame); it needs the sensor's strobe or FSIN signal. Eye safety: IEC 62471 IR-A cornea/lens limit (100 W/m^2 for t > 1000 s), applied to 850 nm only. The retinal and (for white) blue-light limits depend on the emitter's radiance and need its datasheet.


### Retro tape, known-phase gated ON-OFF (K = 3): detection after lock (6 sequences per ground)

| Configuration | Detected | grass | concrete | asphalt | First pose ms | Wrong poses / frame | Lateral p95 cm | Yaw p95 deg |
|---|---|---|---|---|---|---|---|---|
| 10 W, +/-30 deg, diamond grade, 4 cm: 1 m | 0.99 | 1.00 | 0.97 | 1.00 | 75 | 0.0000 | 0.08 | 1.72 |
| 10 W, +/-30 deg, diamond grade, 4 cm: 3 m | 1.00 | 1.00 | 0.99 | 1.00 | 90 | 0.0000 | 0.10 | 1.29 |
| 10 W, +/-30 deg, diamond grade, 4 cm: 6 m | 1.00 | 1.00 | 1.00 | 1.00 | 80 | 0.0000 | 0.16 | 1.05 |
| 10 W, +/-30 deg, diamond grade, 4 cm: 9.144 m | 0.99 | 1.00 | 0.98 | 0.99 | 80 | 0.0000 | 0.39 | 0.98 |
| 10 W, +/-30 deg, diamond grade, 4 cm: 12 m | 0.95 | 1.00 | 0.88 | 0.98 | 95 | 0.0000 | 0.69 | 1.09 |
| 3 W: 9.144 m | 0.04 | 0.03 | 0.08 | 0.01 | 430 | 0.0000 | 0.86 | 0.84 |
| 3 W: 12 m | 0.02 | 0.00 | 0.05 | 0.00 | 230 | 0.0000 | 1.21 | 0.51 |
| 20 W: 9.144 m | 0.97 | 1.00 | 0.96 | 0.97 | 80 | 0.0000 | 0.24 | 1.14 |
| 20 W: 12 m | 0.94 | 1.00 | 0.83 | 0.99 | 105 | 0.0000 | 0.37 | 0.83 |
| Type III/IV: 9.144 m | 0.95 | 1.00 | 0.95 | 0.91 | 90 | 0.0000 | 0.69 | 1.18 |
| Type III/IV: 12 m | 0.31 | 0.15 | 0.61 | 0.16 | 220 | 0.0000 | 1.01 | 1.25 |
| Type I: 9.144 m | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.0000 | - | - |
| Type I: 12 m | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.0000 | - | - |
| 2 cm patches: 9.144 m | 0.98 | 0.99 | 0.97 | 0.99 | 80 | 0.0000 | 0.39 | 0.98 |
| 2 cm patches: 12 m | 0.10 | 0.00 | 0.12 | 0.17 | 140 | 0.0000 | 0.71 | 1.25 |
| illuminator 630 nm red: 9.1 m | 0.99 | 1.00 | 0.99 | 0.99 | 90 | 0.0000 | 0.28 | 0.95 |
| illuminator white: 9.1 m | 0.99 | 1.00 | 1.00 | 0.98 | 70 | 0.0000 | 0.31 | 1.44 |
| 3 W in a +/-20 deg beam: 9.1 m | 0.97 | 1.00 | 0.92 | 1.00 | 75 | 0.0000 | 0.60 | 0.68 |
| exposure metered on the ground (30% FS): 9.1 m | 0.66 | 1.00 | 0.99 | 0.00 | 80 | 0.0000 | 0.36 | 1.22 |


### Retro tape stressors at 9.1 m (10 W, +/-30 deg, diamond grade, 4 cm)

| Stressor | Detected | grass | concrete | asphalt | Wrong poses / frame (payload) | False constellations / empty frame | Empty frames |
|---|---|---|---|---|---|---|---|
| sun 5 deg from the camera direction | 0.00 | 0.00 | 0.00 | 0.00 | 0.0000 | 0.0000 | 2160 |
| sun 15 deg from the camera direction | 0.86 | 0.98 | 0.82 | 0.78 | 0.0000 | 0.0000 | 2160 |
| water under the drone (20 glints switching with the light) | 0.85 | 0.93 | 0.72 | 0.90 | 0.0000 | 0.0000 | 2160 |
| 10 stray retroreflectors switching with the light | 0.55 | 0.17 | 0.66 | 0.83 | 0.0000 | 0.0000 | 2160 |
| dirt / wear: R_A halved | 0.92 | 0.98 | 0.94 | 0.85 | 0.0000 | - | 0 |
| no stressor (30 glints) | - | - | - | - | - | 0.0000 | 2160 |


### Retro tape, continuous light, single-frame bright-spot detector (share of frames)

| Configuration | Detected | grass | concrete | asphalt | Wrong poses / frame |
|---|---|---|---|---|---|
| no illuminator (white dots only), 3 m | 1.00 | 1.00 | 1.00 | 1.00 | 0.0000 |
| no illuminator (white dots only), 9.144 m | 0.01 | 0.00 | 0.00 | 0.03 | 0.0000 |
| no illuminator, empty scene, 9.1 m | - | - | - | - | 0.0000 |
| 10 W continuous, 3 m | 1.00 | 1.00 | 1.00 | 1.00 | 0.0000 |
| 10 W continuous, 9.144 m | 0.39 | 0.00 | 0.18 | 0.98 | 0.0000 |
| 10 W continuous, empty scene, 9.1 m | - | - | - | - | 0.0000 |
| 10 W continuous, sun 15 deg, 9.1 m | 0.48 | 0.22 | 0.23 | 0.99 | 0.0000 |


### Identity from patch geometry alone: distinguishable 5-patch layouts in 30 x 30 cm

| Residual budget | Patch cm | Layouts found (greedy lower bound) | Decode errors at 12 m |
|---|---|---|---|
| image as seen (off-axis perspective + tilt): tau 5% | 2.0 | 1919 | 0 / 300 |
| image as seen (off-axis perspective + tilt): tau 5% | 4.0 | 542 | 0 / 300 |
| rectified with the IMU attitude (tilt only): tau 3% | 2.0 | 2502 | 0 / 300 |
| rectified with the IMU attitude (tilt only): tau 3% | 4.0 | 625 | 0 / 300 |

A layout is kept if every wrong labelling of itself and every other kept layout leaves a scale-free similarity residual of at least 2 tau. Patch centres at least patch + 3.5 cm apart (resolvable at 12 m). Decode test: tilt up to 10 deg, 0.15 px noise, 12 m; nearest layout wins.


### Stray retroreflectors that switch with the light: false constellations (geometry + range check only)

| Scene | False constellations | Frames |
|---|---|---|
| 5 stray retroreflectors in view, random positions | 0 | 4000 |
| 10 stray retroreflectors in view, random positions | 0 | 4000 |
| 20 stray retroreflectors in view, random positions | 0 | 4000 |
| 40 stray retroreflectors in view, random positions | 0 | 4000 |


### CAD-embedded tag36h11: detection by placement and altitude (3 grounds pooled, tag-metered exposure)

| Placement | 1 m | 2 m | 3 m | 6 m | 9.1 m | 12 m | Lateral p95 cm (<= 3 m / >= 9 m) | Yaw p95 deg (<= 3 m / >= 9 m) | Wrong IDs |
|---|---|---|---|---|---|---|---|---|---|
| end face, D 20 cm (tag 13.4 cm), printed | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.08 / - | 1.00 / - | 0 |
| end face, D 20 cm (tag 13.4 cm), twotone | 0.98 | 1.00 | 1.00 | 0.98 | 0.00 | 0.00 | 0.08 / - | 1.15 / - | 0 |
| end face, D 30 cm (tag 20.2 cm), printed | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.17 / 0.07 | 0.97 / 1.00 | 0 |
| end face, D 30 cm (tag 20.2 cm), twotone | 1.00 | 1.00 | 1.00 | 0.98 | 1.00 | 0.00 | 0.17 / 0.08 | 1.00 / 0.84 | 0 |
| end face, D 40 cm (tag 26.9 cm), printed | 0.85 | 1.00 | 0.98 | 1.00 | 1.00 | 1.00 | 0.30 / 0.07 | 0.96 / 0.82 | 0 |
| end face, D 40 cm (tag 26.9 cm), twotone | 0.92 | 1.00 | 1.00 | 1.00 | 1.00 | 0.95 | 0.32 / 0.07 | 0.99 / 1.01 | 0 |
| lying, wrapped 12 cm tag x1 | 0.20 | 0.25 | 0.10 | 0.02 | 0.00 | 0.00 | 0.18 / - | 0.11 / - | 0 |
| lying, wrapped 12 cm tag x4 | 0.63 | 0.68 | 0.67 | 0.08 | 0.00 | 0.00 | 0.17 / - | 0.15 / - | 0 |
| lying, wrapped 20 cm tag x1 | 0.02 | 0.10 | 0.17 | 0.12 | 0.05 | 0.00 | 0.46 / - | 0.25 / - | 0 |
| lying, wrapped 20 cm tag x4 | 0.30 | 0.37 | 0.43 | 0.32 | 0.07 | 0.00 | 0.40 / - | 0.19 / - | 0 |
| upright, wrapped 20 cm tag x1 on the wall | 0.00 | - | 0.00 | 0.00 | 0.00 | - | - | - | 0 |
| upright, wrapped 20 cm tag x4 on the wall | 0.00 | - | 0.00 | 0.00 | 0.00 | - | - | - | 0 |

End face: yaw = tag heading against the payload's own yaw. Lying: yaw against the true projected tag.


### Lying cylinder: detection against roll (|roll| of the tag centre from straight up), h <= 6 m

| Wrapped tags | |roll| (0, 15] | |roll| (15, 30] | |roll| (30, 45] | |roll| (45, 60] | |roll| (60, 90] | |roll| (90, 180] |
|---|---|---|---|---|---|---|
| x1, 12 cm | 0.86 | 0.71 | 0.14 | 0.00 | 0.00 | 0.00 |
| x1, 20 cm | 0.96 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 |
| x4, 12 cm | 0.67 | 0.36 | 0.13 | 0.22 | 0.73 | 0.55 |
| x4, 20 cm | 0.88 | 0.25 | 0.04 | 0.00 | 0.48 | 0.36 |


### Same-colour relief (recessed dark cells, 2.0 cm cells): detection against sun elevation, 3 and 6 m

| Relief depth | 10 deg | 20 deg | 30 deg | 45 deg | 60 deg | 75 deg |
|---|---|---|---|---|---|---|
| 2 mm | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 5 mm | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 10 mm | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

Contrast only where a wall shadows a recess: a strip depth / tan(elevation) wide.


### ID scheme 2: same tag + 8-bit ring code (D 30 cm), given the tag was found

| Contrast | Altitude m | Tag found | Ring ID read | Wrong ring IDs |
|---|---|---|---|---|
| printed | 1 | 57 | 0.84 | 0 |
| printed | 2 | 60 | 1.00 | 0 |
| printed | 3 | 60 | 1.00 | 0 |
| printed | 6 | 60 | 1.00 | 0 |
| printed | 9.144 | 60 | 1.00 | 0 |
| printed | 12 | 0 | - | 0 |
| twotone | 1 | 60 | 0.88 | 0 |
| twotone | 2 | 60 | 1.00 | 0 |
| twotone | 3 | 60 | 1.00 | 0 |
| twotone | 6 | 59 | 1.00 | 0 |
| twotone | 9.144 | 60 | 1.00 | 0 |
| twotone | 12 | 0 | - | 0 |


### Markerless model fit: share of gross yaw errors (> 20 deg) / p95 of the rest (deg)

| Payload and feature | 1 m | 3 m | 6 m | 9.1 m | 12 m | Feature size at 9.1 m (px) |
|---|---|---|---|---|---|---|
| upright, no features, 4 cm | 0.92 / - | 0.92 / - | 1.00 / - | 0.92 / - | 0.92 / - | 4.1 |
| upright, 1 latch, 2 cm | 0.08 / 2.3 | 0.33 / 1.4 | 0.92 / - | 0.75 / - | 0.83 / - | 2.0 |
| upright, 1 latch, 4 cm | 0.08 / 2.7 | 0.25 / 4.3 | 0.33 / 4.6 | 0.50 / 4.0 | 0.58 / 6.1 | 4.1 |
| upright, 1 latch, 6 cm | 0.00 / 2.5 | 0.08 / 2.4 | 0.25 / 6.2 | 0.42 / 8.5 | 0.42 / 8.4 | 6.1 |
| upright, 2 latches 180 deg apart, 4 cm | 0.42 / 1.3 | 0.50 / 0.5 | 0.67 / - | 0.67 / - | 0.67 / - | 4.1 |
| upright, handle on top, 4 cm | 0.00 / 4.7 | 0.00 / 7.5 | 0.08 / 10.2 | 0.33 / 14.7 | 0.33 / 18.0 | 4.1 |
| upright, notch on top rim, 4 cm | 0.00 / 2.7 | 0.00 / 3.1 | 0.00 / 4.6 | 0.33 / 11.2 | 0.33 / 14.7 | 4.1 |
| lying, no features, 4 cm | 0.50 / 0.1 | 0.08 / 0.5 | 0.58 / 1.2 | 0.50 / 5.3 | 0.33 / 10.1 | 4.1 |
| lying, handle on one end, 2 cm | 0.58 / 0.2 | 0.25 / 0.6 | 0.33 / 0.7 | 0.33 / 6.1 | 0.42 / 9.7 | 2.0 |
| lying, handle on one end, 4 cm | 0.17 / 0.2 | 0.00 / 0.8 | 0.08 / 1.0 | 0.42 / 3.5 | 0.33 / 1.4 | 4.1 |
| lying, handle on one end, 6 cm | 0.00 / 0.3 | 0.00 / 0.7 | 0.00 / 1.2 | 0.17 / 4.9 | 0.08 / 3.8 | 6.1 |

12 trials per cell. 'No features' and '2 latches' are symmetric: gross errors there are the symmetry (any yaw for an upright plain cylinder; 180 deg for the others).
