# CAD-model 6-DoF pose research: DONE (2026-11-19)

Repo: %USERPROFILE%\projects\dbvf_pose_research (git init'd, nothing committed). Deliverable: REPORT.md.

Key points:
- Lateral at 1-3 m is system-limited (uses marker_compare budget); vision choice matters for yaw.
- Yaw: lying cylinder = easy (edges give axis to ~0.01-0.07 deg, only 180 deg flip left).
  Upright cylinder at nadir = silhouette has zero yaw info; need a unique feature.
  sigma_yaw = sigma_px*(h/fx)/r. Feature >=10-15 px (learned) or >=4-5 px silhouette bump; decide yaw at <=2-3 m.
- Ranking: 0 yaw-tolerant latch; 1 integrated flat two-tone tag36h11 + IPPE; 2 classical circle/edge fit +
  polar-unwrap circular-correlation yaw histogram + edge tracker; 3 YOLO-pose keypoints+PnP (synthetic + tag auto-labels);
  4 dense correspondence (too slow); 5 FoundationPose/MegaPose (RGB-D / seconds / Orin Nano memory) = offline labelling only.
- Open questions for team: upright or lying? latch yaw tolerance? can the lid carry a flat marker?
