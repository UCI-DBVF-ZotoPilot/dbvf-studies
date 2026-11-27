# Week summary: finding a payload from a drone camera (2026-11-16 to 2026-11-20)

*Written for a non-technical audience. The technical detail is in REPORT.md (this folder) and
in dbvf_beacon_detect/FINDINGS.md.*

## What we are trying to do

A drone hovers 9 m (30 ft) above a payload on the ground. Its downward camera must:
1. **find** the payload;
2. **say which payload it is;**
3. **measure where it is to a few centimetres, and which way it faces (yaw), to within about ±2°**,

all in daylight, in real time, on a small onboard computer (Jetson Orin Nano).

The approach: put something easy to see on the payload, either a pattern of small blinking lights
or a printed marker, and have computer vision turn what the camera sees into a position.

## Where we are, in one picture

| Stage | Status |
|---|---|
| A camera stream good enough to work with | **done** (phone prototype, ProtoCam) |
| Detecting a faint blinking light in real video | **done on real footage**: daylight (37 ft) and night (streetlit) |
| Choosing the best marker design, with numbers | **done in simulation**: LEDs, printed tags, reflective tape, shape-only |
| Accuracy and reliability estimates | **done in simulation**, including sun, glints, blur, compression |
| A compact 5x5 cm beacon board | **designed and simulated**; not built |
| Testing on the real drone camera and real hardware | **next**: a half-day bench test is planned and costed (about $75-180, nothing bought) |
| Running on the drone's computer | **estimated**, not yet run |

**In short: the method is worked out and checked thoroughly in a realistic simulator, and the
core detection has worked on real phone video. It has not yet been tried on the actual drone
camera or a real beacon board.**

## What happened this week

### 1. The camera (ProtoCam)

We used an Android phone app (ProtoCam) as a stand-in for the drone camera. It records 1280x720
video at a steady **100 frames per second**, with an accurate timestamp on every frame. In long
test runs it dropped no frames at all. It can also crop to 1280x800, the drone camera's format.

This mattered for two reasons:
- **Timing:** the detection method relies on timing, so every frame must arrive exactly 10 ms apart.
- **Real footage:** it produced the clips used in the next section.

We also learned that the phone's video compression (H.264) blurs fast blinks. The drone camera
(OV9281) compresses each frame on its own (MJPEG), which should not have that problem.

### 2. Detecting a real blinking light in real video

- **Daytime clip (about 37 ft):**
  - a small red LED on a breadboard, blinking once a second;
  - it was **invisible to the eye in any single frame**: a tiny brightness change in a 2x2 pixel spot;
  - the software still found it, and **ranked it #1 in the whole picture**;
  - it needed about 7 seconds of video for that.
- **Night clips (9 recordings, streetlit lawn):**
  - the beacon was found **without being told where to look in all 7 clips where it was on**;
  - there were **no false alarms** in the 2 clips where it was off;
  - the faintest case was a change of 0.6 of a brightness step, invisible in every frame, and still
    found after a minute;
  - the software also spotted **2 clips that had been mislabelled**, on its own.
- **A faster detector:** we built a version that does the same analysis about 20x faster (12 seconds
  instead of 4-5 minutes for a clip).

### 3. Choosing the marker (simulation)

We built a simulator that recreates what the drone camera would see:
- **Light:** sunlight on grass, concrete and asphalt, with real background images.
- **Camera:** lens blur, sensor noise, video compression and camera shake.
- **Reflections:** sun glints (water, metal, leaves).
- **The markers themselves.**

That let us test thousands of situations we could not film yet. The comparison:

| Option | How it works | Result at 30 ft | Main weakness |
|---|---|---|---|
| **Blinking red LEDs (30x30 cm pattern)** | five lights blink a code; the camera finds the rhythm | **finds it 97-100% of the time**, even among hundreds of glints | needs power on the payload |
| **Printed tag (like a QR code)** | the camera reads a black-and-white square | works to about 9 m with a 30 cm tag | a sun reflection on the tag blinds it (0%) |
| **Reflective tape + a light on the drone** | road-sign tape shines back at the drone's own light | **95-100% from 1 to 12 m** | fails when the sun is almost directly behind the drone |
| **Tag moulded into the payload** | a tag built into the payload's lid | works to the distance its size allows (30 cm lid: about 9 m) | needs a large flat top |
| **Shape only (no marker)** | the computer matches the payload's known 3-D shape | not reliable for direction beyond about 6 m | a plain cylinder looks the same from every side |

### 4. The compact 5x5 cm LED board

A small battery-powered board with five deep-red LEDs, one raised on a post. This week it got its
first full image-level test in the simulator.
- **With a red filter on the camera** (a ~$12 glass disc): it is detected at 30 ft with very
  little power. The battery lasts 4-10 hours.
- **Without a filter**, which is the current plan so the camera can also be used for other things,
  in full sun: the LEDs must run **about 4-8x brighter** (80-160 mA each instead of 20 mA). The small
  battery then lasts only 0.7-1.3 hours, against the 2 hours needed. So without a filter it needs
  a bigger battery and stronger LED drivers.
- **Status:** a full simulated descent from 30 ft to touchdown is running now.

## How the maths works (plain language)

### Finding a faint light: "listen on the beat"

A small LED 30 ft away in daylight is fainter than the sparkle of grass. The trick is that it
**blinks in a known rhythm**.
- **Subtract.** Take a picture with the light on, subtract the next picture with it off. Everything
  that did not change (grass, the ground, the payload) cancels to zero; the LED remains.
- **Repeat over many blinks.** Averaging many on-minus-off pairs makes the LED's signal grow while
  random noise averages away.

It is like hearing a ticking clock in a noisy room by listening exactly on each tick. In the night
clips, a light far too faint to see in any frame was found this way.

### Telling the beacon from glints: "check the rhythm"

Sun glints on water or leaves also flicker. But the beacon blinks a specific coded rhythm: it can
only switch after 2, 4, 6 or 8 frames, and it always alternates on and off. A random glint matches
that rhythm by chance only about 1 time in 3 for each step. So we require **three correct steps in a
row** (1 in 27 or less) before trusting a spot.

In the simulator:
- the old method found the beacon only 2% of the time among 300 glints;
- the rhythm check finds it **97%** of the time, with no false alarms.

### From a dot in the picture to a position on the ground: "direction times height"

A camera is like a pinhole. Every pixel looks along one known direction. Once we know which pixel
the payload is in, we know the direction from the drone to the payload. The drone's rangefinder
gives its height. **Position on the ground = direction × height.**

Things shrink with distance: at 9 m one pixel covers about 1 cm of ground, at 1 m about 1 mm. So
the closer the drone gets, the more precise it becomes.

### Which way the payload faces, and which dot is which: "a constellation"

The lights sit in a deliberately lopsided pattern, like a star constellation, with one light raised
on a post.
- **Which dot is which:** the computer tries every way of matching the five dots to the five lights
  (120 ways) and keeps the one that fits.
- **Pose:** from how the pattern appears (its size, rotation and perspective), a standard method
  called **PnP** ("Perspective-n-Point") works out the exact distance, offset and heading.

It is the same idea as a sailor fixing a position from known stars. The drone's own tilt sensor is
used to steady the result.

### What limits the accuracy: "small angles grow with height"

A tiny error in the drone's knowledge of its own tilt becomes a position error on the ground. **A
0.1° error at 30 ft moves the answer by 1.6 cm.** So:

| Height | Position error (95% of the time) |
|---|---|
| 30 ft | about ±8 cm |
| 10 ft | about ±2.6 cm |
| 7.5 ft | **about ±2 cm**, the target |

The error keeps shrinking as the drone descends. The marker itself is 10-100x more precise than
this. The remaining error comes from the drone (tilt sensor, camera mounting, calibration), not
from the vision.

### Why a filter helps so much

Sunlight contains every colour, and the camera adds them all up, so the sunlit ground is very
bright. A red filter lets through only a narrow band of colour around the LED's own, blocking most
of the sunlight while keeping almost all of the LED's light. That makes the LED 7-29x easier to see,
depending on the ground. That is the whole reason the small board needs either a filter or much
more power.

## Key numbers to remember

| | |
|---|---|
| Detection of the LED pattern at 30 ft (simulated, full sun, glints) | 97-100% |
| False alarms with nothing there | 0-1 in about 3000 frames |
| Wrong payload ID | 0 seen |
| Time to first position after the lights appear | about 0.1 s |
| Whole-system position accuracy, 30 ft / 10 ft | ±8 cm / ±2.6 cm (95%) |
| Heading (yaw) accuracy | about ±1-1.5° |
| Real-video detection | daytime 37 ft and 7 night clips: all found, #1 in the frame |

## What is not proven yet

- **Mostly simulated.** Everything except the real phone clips comes from the simulator: realistic,
  but not yet confirmed by measurement.
- **Untested hardware:** the drone camera itself (OV9281) and the beacon board have not been tested.
- **Assumed sensitivity:** the camera's sensitivity to red light is not published; we assumed a
  typical value. If it is lower, the unfiltered board needs even more power.
- **Assumed reflections:** real glint behaviour (how often water or leaves sparkle) is modelled, not
  measured.

## Next steps

1. **Bench test (half a day, about $75-180 of parts):** the drone camera, red LEDs, an optional
   filter disc, and tape, outdoors at 10-40 ft in sun. It confirms or corrects the simulator's key
   numbers.
2. **Decide on the filter** for the drone camera (simplest, cheapest), or accept a bigger battery
   and stronger LED drivers.
3. **Build one beacon board** and measure its real brightness and battery life.
4. **Run the detector on the drone's computer** with a real camera feed.

## Glossary

- **FPS:** frames (pictures) per second. 100 FPS is one picture every 10 ms.
- **Pixel:** one dot of the camera picture (1280 x 800 of them).
- **Glint:** a bright sun reflection off water, metal, glass or leaves.
- **Blink code:** the on/off rhythm the lights follow; it identifies them and separates them from
  glints.
- **Yaw:** which way the payload faces, as seen from above.
- **PnP:** the standard method that turns known points seen in a picture into a 3-D position and
  direction.
- **Bandpass filter:** a coloured glass disc that passes only a narrow range of colours.
- **mA (milliamps):** how much current an LED draws; more current gives more light and drains the
  battery faster.
