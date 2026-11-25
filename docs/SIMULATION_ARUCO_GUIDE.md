# Physical Simulator & Optional ArUco Tracking Guide

> **Scope & Safety Notice:** This module is strictly experimental and for physical surgical simulation practice. Marker tracking provides 2D image localization (or calibrated 3D pose estimation when intrinsic calibration is supplied) and must **never** be described or used as validated surgical skill assessment or clinical navigation.

## 1. Camera Calibration Requirements

Without intrinsic camera calibration, ArUco coordinates remain **normalized 2D image coordinates (`[0..1]`)**. To compute 3D pose (`rvec`, `tvec`), an educator or lab engineer must calibrate the specific webcam/endoscope lens at its fixed focal length:
1. Capture 15–25 varied views of a printed planar chessboard pattern.
2. Estimate camera intrinsics (`camera_matrix`) and lens distortion (`dist_coeffs`) via `cv2.findChessboardCorners` and `cv2.calibrateCamera`.
3. Store calibration JSON keyed by camera resolution/device ID before invoking `cv2.solvePnP`.

## 2. Marker Detection Interface (`backend/app/surgical_vision/aruco_tracker.py`)

- **Interface:** `ArucoTrackerInterface` (`is_available()`, `detect_markers(image_bgr)`).
- **Default Implementation:** `OpenCVArucoTracker(dictionary_name="DICT_4X4_50")` using OpenCV's built-in `cv2.aruco.ArucoDetector`.
- **Output (`ArucoMarkerDetection`):**
  - `marker_id`: integer marker ID.
  - `dictionary`: dictionary name (`DICT_4X4_50`).
  - `center_normalized`: `{ "x": 0..1, "y": 0..1 }`.
  - `corners_normalized`: 4 clockwise corner points in `[0..1]`.
  - `calibrated_3d_pose`: `False` until intrinsic camera calibration is provided.

## 3. Coordinate Mapping

- Pixel coordinates `(px, py)` from OpenCV are divided by image `(width, height)` and clamped to `[0.0, 1.0]`.
- Frontend SVG overlays map `(x * 100, y * 100)` inside `viewBox="0 0 100 100"` so marker polygons scale consistently across responsive viewport sizes.

## 4. Future Instrument Tracking Integration

- Replaceable interface `InstrumentDetectionAdapter` in `backend/app/surgical_vision/instrument_adapter.py` separates frame sampling from ML inference.
- Exported instrument detection models (e.g., trained on CholecT50 bounding boxes) can be mounted in `models/instruments/` with a `manifest.json`, while ArUco markers provide complementary geometric reference on physical box trainers.

## 5. Known Accuracy Limitations

- **Rolling shutter & motion blur:** Rapid instrument movements at low webcam frame rates blur marker corners.
- **Specular glare & occlusion:** Metallic laparoscopic tools and moist simulator tissues cause reflections or partial marker occlusion, dropping detections.
- **Scale ambiguity without calibration:** Uncalibrated monocular 2D detections cannot measure physical distance in millimeters.
- **Not a skill score:** Detection counts, latency, and marker positions are telemetry only—not competency grading.
