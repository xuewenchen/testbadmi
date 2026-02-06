"""
Pose Detection Module using MediaPipe Pose

This module provides human pose detection functionality using Google's MediaPipe Pose library.
It extracts 33 body landmarks per frame including head, shoulders, elbows, wrists, hips, knees, and ankles.
"""
import cv2
import mediapipe as mp
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict


@dataclass
class Keypoint:
    """Represents a single keypoint with x, y coordinates and visibility"""
    x: float
    y: float
    z: float  # Depth
    visibility: float

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FrameKeypoints:
    """Represents all 33 keypoints for a single frame"""
    frame_index: int
    timestamp: float
    keypoints: Dict[int, Keypoint]  # Landmark index -> Keypoint

    def get_keypoint(self, index: int) -> Optional[Keypoint]:
        """Get a specific keypoint by index"""
        return self.keypoints.get(index)

    def to_dict(self) -> dict:
        return {
            "frame_index": self.frame_index,
            "timestamp": self.timestamp,
            "keypoints": {k: v.to_dict() for k, v in self.keypoints.items()}
        }


class PoseDetector:
    """
    MediaPipe Pose detector wrapper for badminton video analysis.

    MediaPipe Pose 33 landmarks:
    0: nose
    1-4: eyes and ears (inner/outer)
    5: left shoulder, 6: right shoulder
    7: left elbow, 8: right elbow
    9: left wrist, 10: right wrist
    11: left hip, 12: right hip
    13: left knee, 14: right knee
    15: left ankle, 16: right ankle
    17: left heel, 18: right heel
    19: left foot index, 20: right foot index
    21-24: hand thumbs and index fingers (left/right)
    25-28: hand pinky and thumb tips (left/right)
    29: left hand tip (additional)
    30: right hand tip (additional)
    31-32: additional hand landmarks

    Key landmarks for badminton analysis:
    - 11, 12: Shoulders (左/右肩)
    - 13, 14: Elbows (左/右手肘)
    - 15, 16: Wrists (左/右手腕)
    - 23, 24: Hips (左/右臀)
    - 25, 26: Knees (左/右膝盖)
    - 27, 28: Ankles (左/右脚踝)
    """

    # MediaPipe Pose landmark indices for badminton analysis
    LANDMARKS = {
        'nose': 0,
        'left_shoulder': 11, 'right_shoulder': 12,
        'left_elbow': 13, 'right_elbow': 14,
        'left_wrist': 15, 'right_wrist': 16,
        'left_hip': 23, 'right_hip': 24,
        'left_knee': 25, 'right_knee': 26,
        'left_ankle': 27, 'right_ankle': 28,
    }

    def __init__(
        self,
        model_complexity: int = 1,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
        static_image_mode: bool = False
    ):
        """
        Initialize the Pose Detector.

        Args:
            model_complexity: 0 for Lite, 1 for Full (more accurate)
            min_detection_confidence: Minimum confidence for detection
            min_tracking_confidence: Minimum confidence for tracking
            static_image_mode: Whether to treat input as static images
        """
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles

        self.pose = self.mp_pose.Pose(
            static_image_mode=static_image_mode,
            model_complexity=model_complexity,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )

    def process_frame(self, frame: np.ndarray, frame_index: int = 0, timestamp: float = 0) -> Optional[FrameKeypoints]:
        """
        Process a single video frame and extract keypoints.

        Args:
            frame: Input frame as numpy array (BGR format from OpenCV)
            frame_index: Frame index in the video
            timestamp: Timestamp in seconds

        Returns:
            FrameKeypoints object with all 33 keypoints, or None if detection fails
        """
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Process the frame
        results = self.pose.process(rgb_frame)

        if results.pose_landmarks is None:
            return None

        # Extract all landmarks
        keypoints = {}
        for idx, landmark in enumerate(results.pose_landmarks.landmark):
            keypoints[idx] = Keypoint(
                x=landmark.x,
                y=landmark.y,
                z=landmark.z,
                visibility=landmark.visibility
            )

        return FrameKeypoints(
            frame_index=frame_index,
            timestamp=timestamp,
            keypoints=keypoints
        )

    def process_video(
        self,
        video_path: str,
        sample_fps: int = 10,
        max_frames: int = None
    ) -> Tuple[List[FrameKeypoints], dict]:
        """
        Process a video file and extract keypoints for sampled frames.

        Args:
            video_path: Path to the video file
            sample_fps: Target sampling rate (frames per second)
            max_frames: Maximum number of frames to process (None = all)

        Returns:
            Tuple of (list of FrameKeypoints, video metadata dict)
        """
        cap = cv2.VideoCapture(video_path)

        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")

        # Get video metadata
        video_fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / video_fps if video_fps > 0 else 0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        video_metadata = {
            "fps": video_fps,
            "frame_count": frame_count,
            "duration": duration,
            "width": width,
            "height": height
        }

        # Calculate sampling interval
        if video_fps > sample_fps:
            frame_interval = int(video_fps / sample_fps)
        else:
            frame_interval = 1

        # Process frames
        frame_keypoints = []
        current_frame = 0
        processed_count = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Sample frames at the specified rate
            if current_frame % frame_interval == 0:
                timestamp = current_frame / video_fps if video_fps > 0 else 0

                result = self.process_frame(frame, current_frame, timestamp)
                if result:
                    frame_keypoints.append(result)
                    processed_count += 1

                    if max_frames and processed_count >= max_frames:
                        break

            current_frame += 1

        cap.release()

        return frame_keypoints, video_metadata

    def draw_landmarks_on_frame(
        self,
        frame: np.ndarray,
        landmarks: List[FrameKeypoints],
        connections: bool = True,
        landmark_drawing_spec: Optional[dict] = None
    ) -> np.ndarray:
        """
        Draw pose landmarks on a frame for visualization.

        Args:
            frame: Input frame
            landmarks: FrameKeypoints object for this frame
            connections: Whether to draw connections between landmarks
            landmark_drawing_spec: Custom drawing specifications

        Returns:
            Frame with landmarks drawn
        """
        if not landmarks or not landmarks.keypoints:
            return frame

        # Convert our keypoints back to MediaPipe format
        pose_landmarks = self.mp_pose.PoseLandmark(
            [(v.x, v.y, v.z) for v in landmarks.keypoints.values()]
        )

        frame_copy = frame.copy()

        if connections:
            self.mp_drawing.draw_landmarks(
                frame_copy,
                pose_landmarks,
                self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=self.mp_drawing_styles.get_default_pose_landmarks_style()
            )

        return frame_copy

    def extract_trajectory(
        self,
        frame_keypoints: List[FrameKeypoints],
        landmark_index: int
    ) -> np.ndarray:
        """
        Extract the trajectory of a specific landmark across all frames.

        Args:
            frame_keypoints: List of FrameKeypoints
            landmark_index: Index of the landmark to track

        Returns:
            Numpy array of shape (n_frames, 2) with x, y coordinates
        """
        trajectory = []

        for frame_kp in frame_keypoints:
            kp = frame_kp.get_keypoint(landmark_index)
            if kp and kp.visibility > 0.3:  # Filter low visibility points
                trajectory.append([kp.x, kp.y])

        return np.array(trajectory) if trajectory else np.array([])

    def get_body_center(self, frame_keypoints: FrameKeypoints) -> Tuple[float, float]:
        """
        Calculate the center point of the body based on shoulders and hips.

        Args:
            frame_keypoints: FrameKeypoints object

        Returns:
            Tuple of (x, y) coordinates of body center
        """
        shoulders = [
            frame_keypoints.get_keypoint(11),
            frame_keypoints.get_keypoint(12)
        ]
        hips = [
            frame_keypoints.get_keypoint(23),
            frame_keypoints.get_keypoint(24)
        ]

        # Filter out None or low visibility points
        valid_points = [p for p in shoulders + hips if p and p.visibility > 0.3]

        if not valid_points:
            return (0.5, 0.5)

        # Calculate average position
        x = sum(p.x for p in valid_points) / len(valid_points)
        y = sum(p.y for p in valid_points) / len(valid_points)

        return (x, y)

    def close(self):
        """Clean up resources"""
        if hasattr(self, 'pose'):
            self.pose.close()

    def __del__(self):
        self.close()
