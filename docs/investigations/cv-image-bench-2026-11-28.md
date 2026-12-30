# Image-in-the-loop estimation bench, 2026-11-28

The image bench replaces `cv_target_emulator` detections with rendered camera
images. A YOLO26-pose ONNX model runs on them on the CPU, and the real chain
(`roi_depth_node` keypoint mode → `target_selector` → `target_tracker` →
`target_manager`) is scored by the estimation suite. Usage is in
[sim's README](../../sim/README.md); this page records the first measurements
and the open gaps.

## Revisions

Sim `5881d22` (rebased for the PR without functional change), ROI `d721dbc`,
bridge `5c20fcf`, thornbots_pkg `0b456b9` (`drift_tolerance_m` 0.100).
Seed 0; default suite of 12 cases, 3 s settle and 30 s scoring each.
Images mode used horizontal FOV 1.204277 rad (69°, the training camera) and
detection confidence threshold 0.1.

Models (YOLO26s-pose, 8 classes, output0 `[1,300,18]`):
`mixed` sha256 `37f684f8…722d27e8` and `sticker` sha256 `52587653…beaa4d91`,
trained on CAD robot scenes with the AM02 light-bar geometry.

## Results

All five configurations completed 12/12 cases. Image accuracy is report-only.

| Configuration | Valid | Centre p95 m | Yaw p95 rad | Yaw-rate p95 rad/s | Frames with detections |
|---|---:|---:|---:|---:|---:|
| emulator | 1.000 | 0.086 | 0.160 | 0.23 | — |
| mixed model, sticker face | 0.979 | 1.666 | 0.741 | 11.67 | 69.7% |
| mixed model, dot-matrix face | 0.982 | 0.265 | 0.732 | 9.76 | 82.0% |
| sticker model, sticker face | 0.784 | 0.212 | 0.734 | 6.57 | 48.3% |
| sticker model, dot-matrix face | 1.000 | 0.196 | 0.768 | — | 80.7% |

Two same-seed loaded runs of the images e2e test gave byte-identical scorer
output (summary sha256 `eda66cc5…f3e875`).

## Findings and gaps

- **Yaw and false spin:** images-mode yaw p95 is about 0.73 rad against 0.16
  for the emulator, and yaw-rate p95 of 6.6–11.7 rad/s makes stationary
  targets look like spinning ones. Plate-normal flips from the keypoint pose
  solve are the leading suspect; unconfirmed.
- **45° outliers:** mixed/sticker's centre p95 is driven by the two
  stationary 45° cases (above 1.5 m).
- **Sticker model on sticker faces:** 0–1 detections out of 2,059 frames in
  the two flat stationary cases.
- **Confidence threshold (open decision):** images mode defaults to 0.1,
  below the node's 0.25.
- **Zero latency:** in lockstep, a state's arrival is its input stamp, so the
  bench models no pipeline latency (CPU inference is about 284 ms/frame).
- **No hit %:** `shot_hit.launch.py` has no images mode yet.
- **Encoder parity:** the CPU letterbox is bilinear; parity with Isaac's
  DnnImageEncoder is unverified ([T43](../ROBOT_TESTS.md#lidar-and-camera)).
- **onnxruntime is not in the sim image;** `sim/scripts/image_bench_deps.sh`
  installs it per container.
