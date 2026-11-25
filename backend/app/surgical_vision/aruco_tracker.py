"""Extensible OpenCV ArUco marker detection interface for future physical simulator tracking.

Experimental educational module only. Without intrinsic camera calibration
(cv2.calibrateCamera), detections provide normalized 2D image coordinates only
and must never be interpreted as millimetric 3D pose or surgical skill metrics.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import cv2
import numpy as np


@dataclass(frozen=True)
class ArucoMarkerDetection:
    marker_id: int
    dictionary: str
    center_normalized: dict[str, float]
    corners_normalized: list[dict[str, float]]
    calibrated_3d_pose: bool = False


class ArucoTrackerInterface(ABC):
    """Abstract interface for physical simulator marker tracking."""

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if OpenCV ArUco detector is available."""

    @abstractmethod
    def detect_markers(self, image_bgr: np.ndarray) -> list[ArucoMarkerDetection]:
        """Detect fiducial markers in a BGR image frame."""


class OpenCVArucoTracker(ArucoTrackerInterface):
    """2D OpenCV ArUco marker detector supporting DICT_4X4_50 by default."""

    def __init__(self, dictionary_name: str = "DICT_4X4_50") -> None:
        self.dictionary_name = dictionary_name
        self._available = hasattr(cv2, "aruco")
        self._detector = None
        if self._available:
            dict_id = getattr(cv2.aruco, dictionary_name, cv2.aruco.DICT_4X4_50)
            aruco_dict = cv2.aruco.getPredefinedDictionary(dict_id)
            params = cv2.aruco.DetectorParameters()
            self._detector = cv2.aruco.ArucoDetector(aruco_dict, params)

    def is_available(self) -> bool:
        return self._available and self._detector is not None

    def detect_markers(self, image_bgr: np.ndarray) -> list[ArucoMarkerDetection]:
        if not self.is_available() or image_bgr is None or image_bgr.size == 0:
            return []
        height, width = image_bgr.shape[:2]
        if width <= 0 or height <= 0:
            return []

        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        corners_list, ids, _rejected = self._detector.detectMarkers(gray)  # type: ignore[union-attr]
        if ids is None or len(ids) == 0:
            return []

        detections: list[ArucoMarkerDetection] = []
        for marker_corners, marker_id_arr in zip(corners_list, np.asarray(ids).reshape(-1)):
            pts = np.asarray(marker_corners).reshape(-1, 2)
            norm_pts = [
                {
                    "x": round(float(np.clip(pt[0] / width, 0.0, 1.0)), 4),
                    "y": round(float(np.clip(pt[1] / height, 0.0, 1.0)), 4),
                }
                for pt in pts
            ]
            cx = round(sum(p["x"] for p in norm_pts) / len(norm_pts), 4)
            cy = round(sum(p["y"] for p in norm_pts) / len(norm_pts), 4)
            detections.append(
                ArucoMarkerDetection(
                    marker_id=int(marker_id_arr),
                    dictionary=self.dictionary_name,
                    center_normalized={"x": cx, "y": cy},
                    corners_normalized=norm_pts,
                    calibrated_3d_pose=False,
                )
            )
        return detections
