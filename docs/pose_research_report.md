# 6-DoF localization of a known, near-cylindrical payload from a drone camera

> **Summary (added 2026-11-27).** Literature study, no code run on real data. Lateral accuracy at
> 1-3 m is limited by the system, so the vision choice matters mainly for **yaw**. A lying cylinder
> is easy (its edges give the axis; only a 180° flip remains); an upright cylinder seen from above has
> no yaw information in its silhouette and needs a unique feature (σ_yaw ≈ σ_px·(h/fx)/r). Ranking:
> a yaw-tolerant latch; a flat two-tone tag36h11 built into the payload + IPPE; classical circle/edge
> fit with a polar-unwrap yaw histogram; YOLO-pose keypoints + PnP; heavy model-based methods
> (FoundationPose, MegaPose) only for offline labelling. References to `dbvf_marker_compare/REPORT.md`
> now mean `docs/marker_compare_report.md` in this repo.

Research report, 2026-11-19. This is a literature study plus back-of-envelope analysis. No code was run
against real data and nothing was bought.

**How to read the claims:**
- **[P]** = a published measurement (with a reference number in square brackets, e.g. [12]).
- **[E]** = my own estimate or calculation. Each one shows its working or its assumptions.
- **[M]** = a result from the sibling simulation study `dbvf_marker_compare/REPORT.md` (synthetic,
  not flight data).

**Setup assumed throughout:**
- OV9281 mono global shutter, 1280x800, fx ≈ 914 px, 70° HFOV, MJPEG at 100 FPS.
- Jetson Orin Nano 8 GB.
- ArduPilot EKF3 with IMU and RTK.
- A mostly cylindrical payload with a CAD model.
- Final approach at 1-3 m, acquisition at about 9 m (30 ft), daytime.

---

## 1. Answer first

1. **Lateral ±2-5 cm at 1-3 m is not the hard part.** [M] The calibrated system error budget is
   0.87 / 1.74 / 2.6 cm (2σ) at 1 / 2 / 3 m. EKF attitude and the camera mount dominate it, not
   vision. Any method below that finds the payload centre to about 1 px meets the target. At 9 m
   you only need to *acquire* the payload and centre over it (8 cm 2σ there [M]). Do not try to
   resolve yaw at 9 m.

2. **Yaw is the whole problem, and it splits in two cases.** Find out which case applies first.
   - **Cylinder lying on its side** (axis horizontal), seen from above: the silhouette is a
     rectangle. Its two long edges give the axis direction to about **0.01-0.07°** [E]. Only a
     180° flip is left to resolve, and a coarse end feature can do that. This case is easy.
   - **Cylinder standing upright** (axis vertical), seen from nadir: the silhouette is a circle
     and carries **zero yaw information**. Yaw must come from features on the top face or from
     bumps on the rim (latches, handles, seams, markings).

3. **What reliable yaw takes, upright case** [E] (working in §5):
   - **Yaw precision** = feature position error ÷ the feature's distance from the axis.
     - For ±2° (2σ) with a feature 15 cm off-axis, you need the feature located to
       **≤ 2.4 / 1.2 / 0.8 px (1σ) at 1 / 2 / 3 m**.
     - Edge, corner and correlation methods reach that (0.1-0.5 px).
     - Learned keypoints, which typically err by 1-3 px, reach it at 1-2 m but are marginal at 3 m.
   - **Detection** (finding the feature reliably, without mistaking another one for it) is the
     real limit.
     - A feature must be roughly **≥ 10-15 px across** for a learned detector, and **≥ 4-5 px of
       silhouette bump** for an edge-based method.
     - A 3 cm latch is 27 / 14 / 9 px at 1 / 2 / 3 m, so it is usable at 1-2 m and marginal at 3 m.
     - It is 3 px at 9 m, so it is useless there.
   - **Two similar latches at 180° apart are worse than one.** The asymmetric feature must be
     unique in yaw, or there must be a second, different cue.

4. **Recommended order, simplest first:**
   - **Step 0: ask whether the latch can tolerate yaw error.** A yaw-tolerant latch (a ring,
     collar, cone, or a gripper with a 4-way or 6-way pattern) removes or relaxes the ±2°
     requirement. It is the cheapest "algorithm". The aerial competitions that succeeded leaned on
     tolerant grippers (§9).
   - **Step 1: a fiducial built into the payload's CAD.** Use a two-tone AprilTag (tag36h11) on a
     **flat** facet of the lid, read with PnP.
     - It is passive, gives ID and yaw for free, and its accuracy is already simulated: [M] yaw
       ≤ 0.23° and lateral ≤ 0.06 cm (vision only) at 1-3 m with a 20 cm tag.
     - It needs **printed or inlaid contrast**, not bare engraving (§6).
   - **Step 2: a classical model-based layer for the general, marker-free path.**
     - **Upright:** a circle fit for position, plus a **polar-unwrap circular correlation** for yaw
       (§4.4). This gives a full yaw likelihood curve, which handles multiple yaw modes directly.
     - **Lying:** a line or cylinder edge fit.
     - Then an edge-based model tracker (ViSP-style, or your own Gauss-Newton loop) to refine.
   - **Step 3, only if step 2 is not robust enough:** a learned detector plus keypoints and PnP
     (YOLO-pose class).
     - Train on synthetic renders of the CAD plus real flights **auto-labelled by the step 1 tag**.
     - Keep the step 2 refinement on top.
   - **Not for this platform now:**
     - Dense-correspondence networks (GDR-Net, ZebraPose, SurfEmb): accurate, but heavy and
       trained per object.
     - Foundation and render-and-compare models (FoundationPose, MegaPose): seconds per initial
       estimate, memory problems on Orin Nano, and FoundationPose needs depth (§3, §7).
     - They remain good **offline labelling and validation tools** on a desktop GPU.

5. **Data to collect now** (§11):
   - camera intrinsics, plus the camera-IMU extrinsics and time offset;
   - flights over a payload mock-up at 1, 2, 3, 5 and 9 m, with a temporary tag board for ground
     truth, deliberate yaw sweeps, several grounds, and sun angles;
   - synchronised ArduPilot logs.
   This footage serves every option on the list.

---

## 2. Ranked candidates

These are vision-only numbers unless stated. The system budget [M] (0.9 / 1.7 / 2.6 cm 2σ at
1 / 2 / 3 m; 8 cm at 9.1 m) adds on top by root-sum-square and dominates lateral accuracy.

| Rank | Approach | Lateral at 1-3 m (vision) | Yaw at 1-3 m | At 9 m | Orin Nano compute | Data needs | Main risks |
|---|---|---|---|---|---|---|---|
| 0 | **Yaw-tolerant latch** (mechanical) | n/a | relaxes or removes the requirement | n/a | none | none | mechanical design effort; may not fit the payload |
| 1 | **Integrated two-tone AprilTag + IPPE PnP** | ≤ 0.06 cm [M] | ≤ 0.23° [M] (20 cm tag) | 20 cm tag = 20 px, marginal; 30 cm recommended [M] | 75-80 FPS at 720p, GPU (Isaac ROS) [P][9]; ROI on CPU 10-20 ms [M estimate] | none to train; CAD change only | sun glint, dirt, paint wear; tag must sit on a flat facet; 0% detection under glint or blur in simulation [M] |
| 2 | **Classical model fit:** circle or edge fit + polar yaw correlation, then an edge or region tracker (ViSP MBT [6], RAPID [7], SRT3D [8]) | 0.1-0.3 cm [E] | 0.2-1.3° [E] if a unique feature ≥ 10 px at ≥ 15 cm radius; **ambiguous otherwise** | position only (the payload is 30+ px) | 1-5 ms per frame in an ROI on CPU [E]; ICG 1.3 ms per frame on one desktop core [P][8b] | CAD model only | clutter and shadows pull edges; needs initialisation; yaw fails if the feature is occluded or looks alike at several angles |
| 3 | **Learned detector + keypoints + PnP** (YOLO-pose style, PVNet [10]) + rank 2 refinement | 0.3-1 cm [E] | 0.5-4° raw [E]; better after refinement | detection only | YOLOv8n detection at 640 px: 120-225 FPS FP16 [P][11]; pose head somewhat slower [E] | about 10⁴-10⁵ synthetic + 10³ real labelled images [E] | symmetric-label confusion (§5); sim-to-real gap; per-payload retraining |
| 4 | **Dense correspondence** (GDR-Net [12], ZebraPose [13], SurfEmb [14]) | 0.2-0.5 cm [E] | good if symmetry is handled correctly | detection only | ZebraPose 52 ms network + 110-250 ms total on an RTX 2080 Ti [P][13], so roughly 0.5-1.5 s on Orin Nano [E] | as rank 3, per object | too slow for 100 FPS; not a fit for embedded first steps |
| 5 | **Novel-object render-and-compare** (MegaPose [15], FoundationPose [16], GigaPose [17]) | good with refinement | good on textured objects; symmetric objects only multimodal | n/a | MegaPose coarse 1.7-2.5 s per object on a desktop GPU [P][15][17]; FoundationPose about 4.7 Hz estimation and 46 Hz tracking on **AGX** Orin [P][16b]; Orin Nano 8 GB hits memory limits [P][16c] | CAD only, no training | FoundationPose expects RGB-D; we have mono grayscale. Too slow; good for offline labelling |

**Why rank 1 sits above rank 2, even though it changes the payload:**
- It is the only option with a known, simulated accuracy.
- It gives ID at the same time.
- It is the auto-labeller that ranks 2-4 need for real-data validation.
- It is passive, so a battery ban does not affect it.

If the payload CAD can never carry a marker, rank 2 becomes rank 1.

---

## 3. Classical and learned methods: what the literature says

### 3.1 Classical model-based

- **ViSP generic model-based tracker** [6].
  - It tracks "moving edges" along the projected CAD edges. It supports line, face, **cylinder**
    and circle primitives, plus KLT points on faces and cylinders.
  - Edges are the documented choice for textureless objects. Depth features work on faces only.
  - It needs a pose to start from and does no detection itself.
  - I found no published accuracy figure for cylinders [P: absence of data].
- **OpenCV `rapid`** (contrib) [7].
  - It implements Harris's RAPID silhouette tracker with Drummond-Cipolla control points. Each
    iteration samples control points on the projected silhouette, searches along the normals for
    Sobel edge maxima, and refines with `solvePnPRefineLM`.
  - It also includes the OLS and GOS textureless trackers.
  - It is small enough to read in an afternoon, and a good model for a from-scratch rewrite.
- **Region-based trackers, SRT3D and ICG** (Stoiber et al., DLR) [8].
  - They separate object from background by statistics along correspondence lines.
  - ICG runs at **1.3 ms per frame on a single CPU core** [P][8b]. ICG also uses depth; SRT3D is
    RGB-only.
  - They are robust in clutter, which edge trackers are not. With a mono camera, intensity
    histograms replace colour [E: discrimination drops if the payload and the ground have similar
    grey levels].
- **Cylinder and ellipse geometry** [18][19].
  - A circle projects to an ellipse. Recovering the circle's pose from one ellipse has a
    **two-fold ambiguity** [P][18][19]. On a drone the ambiguity is resolved by the known gravity
    direction (EKF attitude) and the assumption that the lid is roughly level.
  - From the two straight limb edges of a cylinder, its pose is recoverable "uniquely if the
    junctions are visible"; otherwise one translational degree of freedom along the axis remains
    [P][19].
  - **No geometry gives yaw about the axis of a perfect cylinder.**

### 3.2 Learned 6D pose

- **Keypoints + PnP:**
  - PVNet [10] votes for 2D keypoints per pixel, then solves RANSAC-PnP. It is robust to
    occlusion.
  - YOLO-pose-style heads [11] regress keypoints directly and are the fastest option to deploy.
  - **DOPE** (keypoints of the cuboid corners) ran fully onboard a Jetson Xavier NX quadrotor and
    reached **93% pick success** on small objects [P][20]. That paper reports success rates, not
    cm errors.
- **Dense correspondence:**
  - GDR-Net [12] regresses 3D coordinates per pixel and learns a PnP layer.
  - ZebraPose [13] encodes surface fragments as binary codes.
  - SurfEmb [14] learns continuous surface embeddings and was state of the art on T-LESS with
    synthetic-only training [P][14].
  - Symmetry handling differs between them (§5.1).
- **Render-and-compare:**
  - CosyPose [21] has a coarse and a refiner network.
  - MegaPose [15] renders 520 hypotheses per object, which takes about 2.5 s; its refiner runs at
    20 Hz during tracking [P][15].
  - GigaPose [17] cuts the coarse stage to 48 ms on a V100 [P].
  - FoundationPose [16] is RGB-D, model-based or model-free, and the strongest generalist. It is
    also the heaviest.
- **BOP benchmark** [22][23][24][25].
  - Unseen-object 6D localisation, 2024 winner: FreeZeV2.1, 82.1 AR on BOP-Classic-Core, at
    24.9 s per image. Best seen-object method: GPose2023, 85.6 AR at 2.7 s per image. Co-op:
    75.9 AR at 0.8 s per image [P][22].
  - **BOP 2022:** GDRNPP trained only on synthetic BlenderProc images scored 82.7 [P][24].
  - **T-LESS**, the textureless, mostly symmetric industrial set: top live leaderboard entries are
    about 0.83 AR for unseen objects [P][22b].
  - ZebraPoseSAT (symmetry-aware) won Best RGB-Only Method at BOP 2023 [P][26].
  - **What this means for us** [E]: BOP scores use symmetry-aware metrics (§5.1). A method can
    score well on T-LESS while being *unable* to tell apart yaw angles that are "almost"
    symmetric. BOP does not reward breaking near-symmetries, so BOP rank does not predict whether
    a method will resolve our yaw.

---

## 4. The core maths, plainly (enough to rebuild from scratch)

### 4.1 Pinhole projection

- A 3D point in the camera frame is **X_c = (X, Y, Z)**, with Z pointing forward along the lens
  axis.
- Its pixel is:

  ```
  u = fx · X/Z + cx
  v = fy · Y/Z + cy
  ```

- Lens distortion is applied to the normalised point (X/Z, Y/Z) before scaling. Use OpenCV's
  radial-tangential model and calibrate it once with a checkerboard.
- A point on the object, **X_o**, reaches the camera frame through the object pose (R, t):
  **X_c = R·X_o + t**. "6-DoF pose" means this R (3 degrees of freedom) and t (3 degrees of
  freedom).
- **Scale, the number used everywhere below:** one pixel covers h/fx metres at range h.

  | Range | 1 px covers |
  |---|---|
  | 1 m | 1.09 mm |
  | 2 m | 2.19 mm |
  | 3 m | 3.28 mm |
  | 9.1 m | 10.0 mm |

- **Back-projection:** a pixel defines a ray. Intersect the ray with the ground (or lid) plane at
  the rangefinder height to get lateral offset. This is what `LANDING_TARGET` angles encode.

### 4.2 PnP: pose from known 3D points and their pixels

- **Given:** N ≥ 4 known model points **P_i** (tag corners, keypoints) and their measured pixels
  **p_i**.
- **Find:** the (R, t) that minimises the reprojection error:

  ```
  E(R,t) = Σ_i || p_i − π(R·P_i + t) ||²
  ```

  where π is the projection in §4.1.
- **Planar points (a tag): use IPPE.**
  - Fit a homography H from the model plane to the image (DLT: each point gives 2 linear
    equations in the 9 entries of H; solve by SVD).
  - IPPE analytically extracts the **two** physically possible poses. A small, far tag can flip
    between them. Pick the one with lower reprojection error, or the one consistent with gravity.
  - OpenCV: `solvePnP(..., SOLVEPNP_IPPE_SQUARE)`.
- **General points: Gauss-Newton or Levenberg-Marquardt refinement.**
  - Write a small pose change as a 6-vector ξ (3 rotation, 3 translation).
  - Linearise: r(ξ) ≈ r₀ + J·ξ, where r is the stacked residuals and J is 2N×6.
  - Solve (JᵀJ + λI)·ξ = −Jᵀr₀, apply ξ, and repeat 3-10 times.
  - The Jacobian of a projected point with respect to ξ has a closed form (any SLAM textbook, or
    ViSP's `vpFeaturePoint` interaction matrix).
- **Uncertainty comes for free:** the pose covariance is Σ ≈ σ_px²·(JᵀJ)⁻¹. Use it to set
  `LANDING_TARGET` and EKF noise, and to gate outliers.

### 4.3 Model fitting to edges (what ViSP, RAPID and your own tracker do)

1. Project the CAD model with the predicted pose. Predict it from the last pose plus the IMU
   rotation since the last frame.
2. Sample points **s_j** every few px along the visible projected contours: the silhouette and the
   sharp internal edges.
3. At each s_j, search ±k px **along the contour normal n_j** for the strongest intensity gradient
   of the right sign. Call the hit **m_j**.
4. The residual is the signed **point-to-line distance**: r_j = n_jᵀ(m_j − s_j(ξ)). It depends on
   the pose only through s_j.
5. Gauss-Newton on Σ ρ(r_j). Use a robust ρ (Huber or Tukey) so that grass and shadow edges are
   down-weighted. 3-5 iterations per frame.

- For a cylinder the silhouette is not a fixed set of model edges. Its two limbs (or its circle,
  in nadir view) must be recomputed from the current pose each iteration. ViSP's cylinder
  primitive does exactly this.
- **Circle centre precision** [E]: fitting a circle to N edge points with noise σ gives a centre
  error of about σ·√(2/N). With N = 200 points at 0.5 px, that is **0.05 px**, so the vision term
  in lateral accuracy is negligible.
- **Axis direction of a lying cylinder** [E]: two edges of length L px, fitted as lines, give an
  angle error of about σ·√12 / (L^1.5·√2).

  | Edge length L | Axis angle error (σ = 0.5 px) |
  |---|---|
  | 100 px | 0.07° |
  | 300 px | 0.014° |

### 4.4 Yaw of an upright cylinder: polar unwrap + circular correlation (the recommended classical yaw)

1. Find the lid circle: its centre (cx, cy) and radius R_px, from §4.3 or a Hough or ellipse fit.
2. **Unwrap the annulus** between radii a·R_px and b·R_px into a rectangle **I(ρ, θ)**: θ is the
   column (for example 360 or 720 columns) and ρ is the row. Use `cv2.warpPolar`.
   - In this image, **a yaw rotation of the payload is a pure horizontal circular shift.**
   - Correct for camera tilt first: warp by the homography of the lid plane, so that the ellipse
     becomes a circle.
3. Render the CAD lid (or a photo of the real lid) at yaw 0 and unwrap it the same way to get the
   template **T(ρ, θ)**.
4. Compute the **circular normalised cross-correlation** over all shifts with one FFT per row:

   ```
   C(ψ) = Σ_ρ IFFT( FFT(I_ρ) · conj(FFT(T_ρ)) )(ψ)
   ```

   normalised per row. This costs O(n log n), well under 1 ms for 720x40 [E].
5. **C(ψ) is the yaw likelihood curve.**
   - Its peak gives yaw. A parabolic fit through the 3 samples at the peak gives sub-column
     precision.
   - **Confidence** = peak height / height of the second-best peak located more than 20° away.
   - If the ratio is below a threshold (for example 1.3, to be tuned), report "**yaw ambiguous**"
     with the list of candidate peaks. Do not report a single number.
   - Integrate over frames by summing log C(ψ) after rotating each frame's curve by the IMU yaw
     change. This is a 1-D histogram filter, and it handles multiple modes natively.
- **Why this suits a near-symmetric cylinder:**
  - It uses *every* asymmetric pixel on the lid (latch, handle, seam, text, scuffs), not one
    keypoint.
  - It is invariant to lighting offset and gain (normalised correlation).
  - It exposes ambiguity honestly.
  - It needs no training data. A CAD render with the right geometry and some real photos are
    enough.
- **Limits:**
  - Sun shadows of the latch rotate with the sun, not with the payload, so they can bias the
    correlation [E]. Mitigations: use edge-magnitude images instead of raw intensity, and give the
    shadow's side a lower weight.

### 4.5 Fusing into the drone frame

- Vision gives the target in the camera frame: **t_c**.
- The relative position in NED is:

  ```
  t_ned = R_nb(t_exp) · (R_bc · t_c + t_bc)
  ```

  - **R_nb(t_exp)** is the EKF attitude **at the exposure timestamp**, not at the time the frame
    arrived.
  - **R_bc** and **t_bc** are the camera-to-body mount calibration.
- Every 0.1° error in R_nb or R_bc moves the target by 0.17 cm per metre of height [M]. That is
  why the budget is system-dominated.
- Yaw: ψ_target = ψ_body(t_exp) + ψ_c, where ψ_c is the target yaw in the camera frame, corrected
  for R_bc.

---

## 5. Symmetry and ambiguity

### 5.1 How the literature handles symmetry

- **Metrics:**
  - **ADD-S** (from PoseCNN [27]) measures the distance to the *closest* model point, so all
    symmetric poses count as correct.
  - **BOP's MSSD and MSPD** take the minimum error over the object's listed symmetry
    transformations [23][28]. A cylinder with a small latch is usually listed as **asymmetric**
    in BOP (for example, T-LESS objects with small features).
  - Being forced to resolve tiny features is exactly what hurts methods on T-LESS.
- **Losses:**
  - GDR-Net computes its loss against the closest symmetric pose [P][29].
  - ZebraPoseSAT maps all ground-truth poses to one canonical pose before encoding [P][26].
  - SurfEmb learns one-to-many correspondences, but then samples one-to-one correspondences for
    RANSAC-PnP [P][29].
  - **Implication for us:** these losses deliberately *give up* on symmetric degrees of freedom.
    For a near-symmetric object, declare it **asymmetric** in training so that the network is
    penalised for the wrong yaw. Then accept that yaw accuracy will be limited by how visible the
    feature is.
- **Carrying multiple modes:**
  - Implicit-PDF [30] outputs a full distribution over rotations and learns symmetry from data. It
    released the SYMSOL set of "nearly symmetric" shapes.
  - SpyroPose [31] extends this to SE(3).
  - **Engineering version** [E]: a 1-D histogram over yaw (§4.4) is the same idea with one degree
    of freedom, and it is all we need. Roll and pitch come from gravity plus the lid plane;
    position comes from the circle.

### 5.2 How big the asymmetric feature must be [E]

**Pixel size of a feature of size s:** s·fx/h. Yaw error for a feature located with error σ_px at
radius r from the axis:

```
σ_ψ = σ_px · (h/fx) / r     (radians)
```

| Height | 1 cm | 3 cm | 5 cm | 20 cm tag | σ_ψ @ σ=0.3 px, r=15 cm | σ_ψ @ σ=1 px | σ_ψ @ σ=3 px | σ_px needed for 1° (1σ), r=10 cm / 15 cm |
|---|---|---|---|---|---|---|---|---|
| 1 m | 9 px | 27 px | 46 px | 183 px | 0.13° | 0.42° | 1.25° | 1.6 / 2.4 px |
| 2 m | 5 px | 14 px | 23 px | 91 px | 0.25° | 0.84° | 2.5° | 0.8 / 1.2 px |
| 3 m | 3 px | 9 px | 15 px | 61 px | 0.38° | 1.25° | 3.8° | 0.53 / 0.8 px |
| 5 m | 2 px | 5 px | 9 px | 37 px | 0.63° | 2.1° | 6.3° | 0.32 / 0.48 px |
| 9.1 m | 1 px | 3 px | 5 px | 20 px | 1.15° | 3.8° | 11.5° | 0.17 / 0.26 px |

**Rules of thumb** (my synthesis, not published thresholds):

- **Precision is rarely the limit at 1-3 m.** Sub-pixel methods (edge fits, tag corners, polar
  correlation over many pixels) reach 0.1-0.5 px. Learned keypoints, typically 1-3 px [E from
  typical PnP-keypoint results], are borderline at 3 m.
- **Discriminability is the limit.** You need:
  - **Edge methods:** the bump or notch must stand **≥ 4-5 px** proud of the silhouette, about
    10× the edge noise. A 2 cm latch is detectable in silhouette to about 4 m.
  - **Learned detectors:** small-object detection degrades below about 10-16 px (the COCO "small"
    class is under 32² px). Aim for a **≥ 15 px** feature at the decision height: a 4-5 cm
    feature at 3 m.
  - **Tags:** tag36h11 needs about 2-3 px per bit cell (10 cells across including the border),
    so a tag of at least 20-30 px. [M] puts the reliable limit for a 20 cm tag below 9 m and
    recommends a 30 cm tag at 9.1 m.
- **Uniqueness:**
  - Two identical latches at 180° give a two-mode answer that **no** algorithm can resolve.
  - Three at 120° give three modes.
  - If the payload has N identical features, put a different-looking cue on one of them (colour
    band, notch, painted stripe), or make the latch accept N orientations.
- **Where yaw is decided:** decide it at **≤ 2-3 m**. From 9 m down to 3 m, servo on position
  only (circle or blob centre) and keep the yaw histogram warm.

---

## 6. Markers built into the object

- **Two-tone beats engraved or embossed for passive use** [E].
  - An engraving or embossing with no colour change shows contrast only through shading. Shading
    depends on sun elevation and on how sharp the groove is, and it vanishes under overcast or
    noon light.
  - Use contrast-producing processes: pad printing, laminated vinyl, laser-marked anodising, a
    two-colour moulded inlay, or a filled engraving (engrave, then fill with black epoxy).
  - Use a matte finish to avoid the glint failure seen in [M] (0% detection with a sun glint on a
    glossy tag).
- **On curved surfaces:**
  - AprilTag's quad detector assumes straight edges. Curvature breaks it beyond small amounts
    [P, qualitative][32]. One spacecraft study still saw 100% detection of large tags on a
    curved mock-up [P][33].
  - Purpose-built cylindrical markers exist: CylinderTag [34] uses projective invariants and
    reports better accuracy and jitter than planar markers on cylinders; PuzzlePoles [35].
  - **Recommendation:** put the tag on the **flat lid** (a nadir view sees it head-on). If the lid
    is not flat, mould a small flat facet. Avoid wrapping a tag around the side wall.
- **Combining a fiducial with model tracking:**
  - Use the tag to *initialise* and *identify*, then the model edges to *track and refine*.
  - Keep the tag as a yaw-disambiguation check whenever it is visible.
  - ViSP's examples initialise its model-based tracker from a tag in this way [6].
  - The tag-to-CAD transform is fixed by design, so the tag pose gives the full object pose
    directly.
- **Separate ID mechanism:** the tag ID gives the payload ID for free. A marker-free alternative is
  a coloured or grey-coded band around the rim, readable by the same polar unwrap (§4.4) as a 1-D
  barcode [E].

---

## 7. Synthetic data and sim-to-real

- **BlenderProc** [36] (physically based rendering, procedural scenes).
  - In BOP 2020, methods trained on its PBR images scored noticeably higher than with
    render-and-paste images.
  - The fifth-best of 26 methods used PBR images only [P][23].
  - BOP 2022: GDRNPP reached 82.7 with BlenderProc synthetic data alone [P][24].
- **Isaac Sim / Replicator** [37]: an equivalent pipeline with domain randomisation and an
  easier ROS link. It is heavier to set up.
- **Domain randomisation** [38]: randomise textures, lighting, sun angle, ground (grass, asphalt,
  concrete), blur, noise, exposure, and **MJPEG compression artefacts**. Render in **grayscale
  with the OV9281's spectral response**: the sensor is near-IR-sensitive and unfiltered, so
  vegetation looks bright in near-IR [E].
- **Auto-labelling real footage with a marker** [39][40][41]: an established recipe.
  - Fix a tag (or tag board) rigidly to the payload with a known offset. The tag's PnP pose gives
    the 6D label of every real frame.
  - PACE reports about **0.9° and 2.3 mm** annotation error with ArUco + PnP [P][41].
  - **Caveat:** the network learns to look at the marker. Inpaint the marker out, or cover the
    marker area in a fraction of the frames. WACV 2024 measured that marker bias is real and that
    inpainting helps [P][40].
  - For us: fly with a temporary, *removable* tag board next to (not on) the payload's
    distinctive features.
- **Offline label refinement:** run MegaPose or FoundationPose (with a stereo or depth rig if
  available) on a desktop GPU to refine labels for frames where the tag is not visible [E].

---

## 8. Real-time on the Orin Nano

**Published:**

| Item | Number | Ref |
|---|---|---|
| Isaac ROS AprilTag, 720p, Orin Nano | 74-81 FPS (about 14 ms latency) | [P][9] |
| YOLOv8n detection, TensorRT FP16, 640x640, Orin Nano (MAXN_SUPER) | 225 FPS (INT8 286, FP32 120); other sources 60-120 FPS | [P][11] |
| FoundationPose refiner network, batch 1, Orin Nano 8 GB | 4.1 ms (network only) | [P][16b] |
| FoundationPose full pipeline, AGX Orin | about 4.7 Hz estimation, 46 Hz tracking (trtexec); users report about 23 FPS end to end | [P][16][16b] |
| FoundationPose on Orin Nano 8 GB | users hit GPU-memory limits converting engines | [P][16c] |
| ICG tracker, one desktop CPU core | 1.3 ms per frame | [P][8b] |

**My estimates [E]:**
- MJPEG decode: 7-10 ms per frame on one CPU core [M]. Try NVJPG hardware decode.
- **Classical ROI tracker** (§4.3 + §4.4): 2-5 ms on one A78 core in a 300x300 ROI.
- **YOLOv8n-pose** at 640 px: about 100-150 FPS FP16.
- **Architecture:**
  - Detect at 10-30 Hz (YOLO or a circle/tag detector, full frame, downscaled).
  - Track at 100 Hz in an ROI predicted from the last pose plus IMU rotation.
  - Re-detect when the track residual or confidence drops.
  - At 9 m, the payload is the only large round object, so a simple blob or circle detector may
    be enough for acquisition.

---

## 9. Precedent

- **MBZIRC 2017 Challenge 3** (pick moving or static objects from the air):
  - ETH-MAV took second in pick-and-place: downward camera, colour detection, an
    **electromagnetic gripper with Hall-sensor contact confirmation** [P][42].
  - Bonn: colour-based detection robust to lighting, a lightweight gripper; third in
    pick-and-place [P][43].
  - Others used monocular detection plus pose-based visual servoing [P][44].
  - **Lesson:** simple, tunable detectors and *mechanically tolerant* grippers won. No team relied
    on full learned 6D pose.
- **MBZIRC 2020** (ball capture, bricks): NimbRo, CMU Tartan and IISc stress robust detection,
  wind, and passive or compliant manipulators [P][45][46].
- **Aerial pick with learned 6D pose:** UIUC (2023) ran DOPE onboard a Xavier NX with visual
  servoing; 93% pick, 86% place [P][20].
- **Precision landing on markers:**
  - Embedded or nested ArUco: 2.03 ± 1.53 cm in simulation [P][47].
  - Field AprilTag/WhyCode landings lose detections in wind [P][48].
  - Landing on moving platforms [P][49].
- **ArduPilot practice** [50][51]:
  - Send `LANDING_TARGET` at ≥ 1 Hz (higher is better).
  - PrecLand assumes a **fixed** sensor latency (PLND_BUFFER, later PLND_LAG), and the target is
    assumed stationary unless an option bit is set.
  - Users report companion-computer latency varying between 30 and 150 ms, which degrades
    PrecLand [P, forum][51].
  - ArduPilot's precision landing uses **position only**. Command yaw separately: guided-mode yaw
    setpoint or `MAV_CMD_CONDITION_YAW` [E: verify against your firmware].

---

## 10. Fusion and latency

- **Budget** [E]:
  - exposure ≤ 2 ms;
  - USB + MJPEG transfer 5-15 ms;
  - decode 7-10 ms;
  - track 2-5 ms;
  - MAVLink 2-5 ms.
  - **Total: about 20-35 ms.**
- **Uncompensated error:**
  - At 0.5 m/s relative drift, 30 ms gives **1.5 cm** of lateral error.
  - At 10°/s attitude rate and 3 m height, 30 ms gives a 0.3° line-of-sight error, which is
    **1.6 cm**.
  - **Timestamp at exposure** and use the attitude from that time (§4.5). The constant part of the
    lag goes into PLND_LAG; the variable part must be small.
- **Recommended split:** run a small Kalman filter on the Jetson.
  - **State:** the target's relative position in NED, target yaw, and a yaw histogram for
    ambiguity.
  - **Prediction:** the drone's EKF velocity, received over MAVLink.
  - **Output:** a smoothed target sent as `LANDING_TARGET` (position fields, `position_valid=1`),
    or as guided setpoints for the final centimetres.
  - **Gating:** reject measurements by their PnP covariance (§4.2).
  - This keeps ArduPilot's EKF untouched, which is the simplest path.

---

## 11. Data to collect now (useful for every option)

1. **Calibration:**
   - OV9281 intrinsics (checkerboard at the flight focus);
   - camera-IMU extrinsics and time offset (Kalibr [52], or a tag-on-the-ground flight
     regression);
   - camera mount angle against an RTK reference.
   [M] shows these dominate lateral error.
2. **Approach flights over a payload mock-up**, built from the CAD with the real latch and
   features:
   - hover and descend at 9, 5, 3, 2 and 1 m;
   - **yaw sweeps of 360° at 3, 2 and 1 m** (this is the data that settles yaw feasibility);
   - a temporary tag board rigidly offset from the payload for 6D ground truth;
   - RTK + ArduPilot dataflash logs at full rate, with camera frames timestamped at exposure.
3. **Conditions:**
   - grass, asphalt, concrete;
   - morning, noon and low sun;
   - overcast;
   - with and without the payload (negatives for false-detection rates).
4. **Close-up stills of the real payload surfaces** under sun, for render material tuning and as
   §4.4 templates.
5. **The CAD export** with materials, and a list of every asymmetric feature with its size and
   radius from the axis. Plug these into §5.2 to see at what height each feature becomes usable.
6. **Questions for the team:**
   - Upright or lying on its side?
   - How much yaw error can the latch tolerate?
   - Can the lid carry a flat two-tone marker?

---

## 12. Simplest-first roadmap (each step stands alone and is testable)

| Step | Build | Proves | Done when |
|---|---|---|---|
| 1 | Pinhole + calibration + back-projection to the ground with the rangefinder; send `LANDING_TARGET` from a centroid | the frames, timing and MAVLink chain | hover holds within the [M] budget over a printed dot |
| 2 | Integrated tag on a lid mock-up: detect → IPPE → fused relative pose with yaw | full 6-DoF at 1-3 m; yaw accuracy against the tag-board ground truth | yaw within ±2° over 360° sweeps |
| 3 | Circle (upright) or line (lying) fit + §4.4 polar yaw correlation, **no tag** | marker-free yaw; the measured confidence ratio against height | yaw curve unimodal at ≤ 2-3 m on the real payload, judged against the step 2 labels |
| 4 | Edge model tracker (§4.3; read OpenCV `rapid` and ViSP MBT for reference) at 100 Hz in an ROI | robustness across frames; latency | runs < 5 ms; no drift over a 60 s hover |
| 5 | Jetson-side target KF + yaw histogram + guided setpoints | closed-loop latch approach | repeatable latch in the field |
| 6 (optional) | YOLO-pose detector trained on BlenderProc + step 2 auto-labels, feeding steps 3-4 | general CAD-only acquisition | detection ≥ 99% at 9 m with no tag in view |

Steps 1-2 reuse `dbvf_marker_compare` code (IPPE, tag pipeline).

---

## 13. Limits of this report

- No algorithm was run on real payload imagery. The yaw feasibility numbers in §5.2 are geometry
  plus typical localisation errors.
- Orin Nano timings for the learned and classical trackers are scaled estimates, not
  measurements.
- Some search results summarised papers from their abstracts. Exact tables (CylinderTag errors,
  per-dataset BOP T-LESS AR) were not extracted.
- The ArduPilot parameter names (PLND_BUFFER and PLND_LAG) and the handling of yaw in
  `LANDING_TARGET` must be checked against the firmware version you fly.

---

## References

1. dbvf_marker_compare `REPORT.md` (sibling project, local), cited as [M].
2. OpenCV camera calibration and solvePnP (IPPE): https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html
3. Collins & Bartoli, "Infinitesimal Plane-based Pose Estimation", IJCV 2014: https://link.springer.com/article/10.1007/s11263-014-0725-5
4. Hartley & Zisserman, Multiple View Geometry (pinhole, DLT, homography): https://www.robots.ox.ac.uk/~vgg/hzbook/
5. Drummond & Cipolla, "Real-time visual tracking of complex structures", TPAMI 2002: https://doi.org/10.1109/TPAMI.2002.1017620
6. ViSP generic model-based tracker: tutorial https://sources.debian.org/src/visp/3.6.0-5/doc/tutorial/tracking/tutorial-tracking-mb-generic.dox ; Trinh et al., "A modular framework for model-based visual tracking using edge, texture and depth features", IROS 2018 https://hal-univ-tlse3.archives-ouvertes.fr/INRIA/hal-01853972
7. OpenCV `rapid` module (silhouette-based 3D tracking): https://docs.opencv.org/4.x/d4/dc4/group__rapid.html
8. Stoiber et al., SRT3D, IJCV 2022: https://arxiv.org/abs/2110.12715 — [8b] ICG, CVPR 2022: https://arxiv.org/abs/2203.05334
9. Isaac ROS AprilTag (performance table): https://github.com/NVIDIA-ISAAC-ROS/isaac_ros_apriltag ; https://nvidia-isaac-ros.github.io/performance/index.html
10. Peng et al., PVNet, CVPR 2019: https://arxiv.org/abs/1812.11788
11. Jetson Orin Nano YOLOv8 benchmarks: https://github.com/hokwangchoi/jetson-orin-nano-benchmarks ; Ultralytics pose task: https://docs.ultralytics.com/tasks/pose/ ; Jetson AI Lab: https://www.jetson-ai-lab.com/tutorial_ultralytics
12. Wang et al., GDR-Net, CVPR 2021: https://arxiv.org/abs/2102.12145
13. Su et al., ZebraPose, CVPR 2022: https://arxiv.org/abs/2203.09418
14. Haugaard & Buch, SurfEmb, CVPR 2022: https://arxiv.org/abs/2111.13489
15. Labbé et al., MegaPose, CoRL 2022: https://arxiv.org/abs/2212.06870
16. Wen et al., FoundationPose, CVPR 2024: https://arxiv.org/abs/2312.08344 ; Isaac ROS pose estimation: https://nvidia-isaac-ros.github.io/repositories_and_packages/isaac_ros_pose_estimation/index.html — [16b] NGC model card (Orin benchmarks): https://catalog.ngc.nvidia.com/orgs/nvidia/teams/tao/models/foundationpose ; [16c] NVIDIA forum, Orin Nano 8 GB limits: https://forums.developer.nvidia.com/t/gpu-limitations-of-foundation-pose-in-jetson-orin-nano-8gb/358377 ; AGX Orin throughput thread: https://forums.developer.nvidia.com/t/cant-reach-the-maximum-capacity-while-running-isaac-ros-foundationpose-in-jetson-agx/307990
17. Nguyen et al., GigaPose, CVPR 2024: https://arxiv.org/abs/2311.14155
18. Pose of a single circle (two-fold ambiguity): https://arxiv.org/abs/1804.04922 ; Orientation duality of circular features: https://www.scitepress.org/Papers/2015/52624/52624.pdf
19. Pose determination of cylinders, cones and spheres from perspective projections (SPIE 1708): https://remotesensing.spiedigitallibrary.org/conference-proceedings-of-spie/1708/0000/Pose-determination-of-cylinders-cones-and-spheres-from-perspective-projections/10.1117/12.58624.full
20. Small form-factor aerial pick-and-place with onboard DOPE (UIUC, 2023): https://arxiv.org/abs/2308.01398 ; DOPE: https://arxiv.org/abs/1809.10790
21. Labbé et al., CosyPose, ECCV 2020: https://arxiv.org/abs/2008.08465
22. BOP Challenge 2024 report: https://arxiv.org/abs/2504.02812 — [22b] BOP T-LESS leaderboard (unseen): https://bop.felk.cvut.cz/leaderboards/pose-estimation-unseen-bop23/t-less
23. BOP Challenge 2020 report: https://arxiv.org/abs/2009.07378
24. BOP Challenge 2022 report: https://arxiv.org/abs/2302.13075
25. BOP Challenge 2023 report: https://arxiv.org/abs/2403.09799
26. SymNet / ZebraPoseSAT (DFKI): https://www-live.dfki.de/fileadmin/user_upload/import/15648_SymNetFINAL.pdf
27. Xiang et al., PoseCNN (ADD-S), RSS 2018: https://arxiv.org/abs/1711.00199
28. Hodaň et al., BOP benchmark and metrics, ECCV 2018: https://arxiv.org/abs/1808.08319
29. SymCode, "Resolving symmetry ambiguity in correspondence-based methods": https://arxiv.org/abs/2405.10557
30. Murphy et al., Implicit-PDF, ICML 2021: https://arxiv.org/abs/2106.05965
31. Haugaard et al., SpyroPose: https://arxiv.org/abs/2303.05308
32. AprilTag on curved surfaces (Q&A, qualitative): https://kiwix.lema.org/stackoverflow.com_en_all_2023-11/questions/73220328/apriltag-pose-detection-on-curved-surface ; Metashape AprilTag notes: https://photogrammetrycommunity.github.io/metashape-expert-manual/workflow/markers-gcps/apriltag-detection/
33. Spacecraft fiducial marker study (curved mock-up): https://arxiv.org/abs/2606.27566
34. CylinderTag: https://arxiv.org/abs/2310.13320 ; code: https://github.com/wsakobe/CylinderTag
35. PuzzlePoles, cylindrical fiducial markers: https://arxiv.org/abs/2511.19448
36. Denninger et al., BlenderProc: https://arxiv.org/abs/1911.01911 ; BlenderProc4BOP: https://github.com/DLR-RM/BlenderProc/blob/main/README_BlenderProc4BOP.md
37. NVIDIA Isaac Sim Replicator: https://docs.isaacsim.omniverse.nvidia.com/latest/replicator_tutorials/index.html
38. Tobin et al., Domain randomization, IROS 2017: https://arxiv.org/abs/1703.06907
39. Underwater monocular 6DoF annotation with an ArUco pose plate + inpainting (SPIE 2025): https://elib.dlr.de/217120
40. Marker bias and inpainting for 6D pose training (WACV 2024): https://cgvr.cs.uni-bremen.de/papers/wacv24/wacv24-paper.pdf
41. PACE dataset (marker-based annotation accuracy): https://arxiv.org/abs/2312.15130
42. ETH-MAV at MBZIRC 2017 (JFR 2019): https://arxiv.org/abs/1710.08275
43. Nieuwenhuisen et al., MBZIRC treasure hunt (ECMR 2017): https://www.ais.uni-bonn.de/papers/ECMR_2017_Nieuwenhuisen_MBZIRC_Treasure_Hunt.pdf
44. Decentralised multi-agent UAS for MBZIRC: https://arxiv.org/abs/1707.03734
45. NimbRo at MBZIRC 2020: https://arxiv.org/abs/2201.03844 ; Beul et al., Field Robotics 2022: https://www.ais.uni-bonn.de/papers/Field_Robotics_2022_Beul.pdf
46. CMU Team Tartan at MBZIRC 2020: https://arxiv.org/abs/2107.01507
47. Embedded ArUco for high-precision UAV landing (SIBCON 2021): https://kpfu.ru//staff_files/F842132796/2021_Embedded_ArUco_a_novel_approach_for_high_precision_UAV_landing.pdf
48. Springer & Kyas, AprilTag/WhyCode landing evaluation: https://arxiv.org/abs/2206.04617
49. Precision landing on a moving platform outdoors: https://arxiv.org/abs/2209.14436
50. ArduPilot precision landing: https://ardupilot.org/copter/docs/precision-landing-and-loiter.html ; MAVLink precision landing: https://ardupilot.org/dev/docs/mavlink-precision-landing.html ; MAVLink LANDING_TARGET: https://mavlink.io/en/messages/common.html#LANDING_TARGET
51. ArduPilot forum, AC_PrecLand latency and outliers: https://discuss.ardupilot.org/t/ac-precland-improvements-and-updates/31614 ; https://discuss.ardupilot.org/t/ac-precland-outlier-rejection-query/141095
52. Kalibr (camera-IMU calibration): https://github.com/ethz-asl/kalibr
