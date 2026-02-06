"""
Trajectory Analyzer Module

This module provides trajectory analysis functionality including:
- Kalman filtering for smooth trajectories
- Velocity and acceleration calculations
- Angle calculations between three points
- Body part movement analysis
"""
import numpy as np
from scipy import signal
from filterpy.kalman import KalmanFilter
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from .pose_detector import FrameKeypoints


@dataclass
class TrajectoryMetrics:
    """Metrics calculated from trajectory analysis"""
    position: np.ndarray  # x, y coordinates over time
    velocity: np.ndarray  # velocity (vx, vy) over time
    acceleration: np.ndarray  # acceleration (ax, ay) over time
    speed: np.ndarray  # scalar speed over time
    displacement: np.ndarray  # total displacement from start

    # Peak detection results
    peak_indices: List[int]  # indices of speed peaks
    peak_times: List[float]  # timestamps of speed peaks
    peak_values: List[float]  # speed peak values

    # Range of motion
    x_range: Tuple[float, float]  # (min_x, max_x)
    y_range: Tuple[float, float]  # (min_y, max_y)
    total_distance: float  # total path distance


class TrajectoryAnalyzer:
    """
    Analyzer for body part trajectories in badminton videos.

    Key analyses:
    1. Trajectory smoothing (Kalman filter)
    2. Velocity/acceleration calculation
    3. Peak detection for timing analysis
    4. Range of motion calculation
    5. Stability analysis
    """

    def __init__(self, fps: float = 30.0):
        """
        Initialize the trajectory analyzer.

        Args:
            fps: Video frame rate for time calculations
        """
        self.fps = fps
        self.dt = 1.0 / fps

    def create_kalman_filter(
        self,
        initial_position: Tuple[float, float],
        process_noise: float = 0.001,
        measurement_noise: float = 0.1
    ) -> KalmanFilter:
        """
        Create a Kalman filter for trajectory smoothing.

        State vector: [x, y, vx, vy]
        Measurement vector: [x, y]

        Args:
            initial_position: Initial (x, y) position
            process_noise: Q matrix scale factor (process uncertainty)
            measurement_noise: R matrix scale factor (measurement uncertainty)

        Returns:
            Configured KalmanFilter object
        """
        kf = KalmanFilter(dim_x=4, dim_z=2)

        # State transition matrix (constant velocity model)
        kf.F = np.array([
            [1, 0, self.dt, 0],
            [0, 1, 0, self.dt],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ])

        # Measurement matrix (observe x, y)
        kf.H = np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0]
        ])

        # Process noise covariance
        kf.Q = np.eye(4) * process_noise

        # Measurement noise covariance
        kf.R = np.eye(2) * measurement_noise

        # Initial state covariance
        kf.P = np.eye(4) * 0.1

        # Initial state
        kf.x = np.array([initial_position[0], initial_position[1], 0, 0])

        return kf

    def smooth_trajectory(
        self,
        trajectory: np.ndarray,
        process_noise: float = 0.001,
        measurement_noise: float = 0.1
    ) -> np.ndarray:
        """
        Smooth a trajectory using Kalman filtering.

        Args:
            trajectory: Array of shape (n, 2) with x, y coordinates
            process_noise: Process noise parameter
            measurement_noise: Measurement noise parameter

        Returns:
            Smoothed trajectory of shape (n, 2)
        """
        if len(trajectory) < 2:
            return trajectory

        # Initialize Kalman filter with first position
        kf = self.create_kalman_filter(
            (trajectory[0, 0], trajectory[0, 1]),
            process_noise,
            measurement_noise
        )

        smoothed = []

        for i in range(len(trajectory)):
            # Predict
            kf.predict()

            # Update
            kf.update([trajectory[i, 0], trajectory[i, 1]])

            # Store position
            smoothed.append([kf.x[0], kf.x[1]])

        return np.array(smoothed)

    def calculate_velocity(
        self,
        trajectory: np.ndarray,
        smooth: bool = True,
        smooth_window: int = 5
    ) -> np.ndarray:
        """
        Calculate velocity from trajectory.

        Args:
            trajectory: Array of shape (n, 2) with x, y coordinates
            smooth: Whether to smooth the velocity signal
            smooth_window: Window size for smoothing (must be odd)

        Returns:
            Velocity array of shape (n, 2) with (vx, vy) in units/second
        """
        if len(trajectory) < 2:
            return np.zeros_like(trajectory)

        # Calculate velocity using central difference
        velocity = np.zeros_like(trajectory)

        # Interior points (central difference)
        velocity[1:-1, 0] = (trajectory[2:, 0] - trajectory[:-2, 0]) / (2 * self.dt)
        velocity[1:-1, 1] = (trajectory[2:, 1] - trajectory[:-2, 1]) / (2 * self.dt)

        # Edge points (forward/backward difference)
        velocity[0, 0] = (trajectory[1, 0] - trajectory[0, 0]) / self.dt
        velocity[0, 1] = (trajectory[1, 1] - trajectory[0, 1]) / self.dt
        velocity[-1, 0] = (trajectory[-1, 0] - trajectory[-2, 0]) / self.dt
        velocity[-1, 1] = (trajectory[-1, 1] - trajectory[-2, 1]) / self.dt

        if smooth and len(velocity) >= smooth_window:
            window = np.ones(smooth_window) / smooth_window
            velocity[:, 0] = np.convolve(velocity[:, 0], window, mode='same')
            velocity[:, 1] = np.convolve(velocity[:, 1], window, mode='same')

        return velocity

    def calculate_acceleration(
        self,
        velocity: np.ndarray,
        smooth: bool = True,
        smooth_window: int = 5
    ) -> np.ndarray:
        """
        Calculate acceleration from velocity.

        Args:
            velocity: Array of shape (n, 2) with (vx, vy)
            smooth: Whether to smooth the acceleration signal
            smooth_window: Window size for smoothing

        Returns:
            Acceleration array of shape (n, 2) with (ax, ay)
        """
        if len(velocity) < 2:
            return np.zeros_like(velocity)

        acceleration = np.zeros_like(velocity)

        # Interior points (central difference)
        acceleration[1:-1, 0] = (velocity[2:, 0] - velocity[:-2, 0]) / (2 * self.dt)
        acceleration[1:-1, 1] = (velocity[2:, 1] - velocity[:-2, 1]) / (2 * self.dt)

        # Edge points
        acceleration[0, 0] = (velocity[1, 0] - velocity[0, 0]) / self.dt
        acceleration[0, 1] = (velocity[1, 1] - velocity[0, 1]) / self.dt
        acceleration[-1, 0] = (velocity[-1, 0] - velocity[-2, 0]) / self.dt
        acceleration[-1, 1] = (velocity[-1, 1] - velocity[-2, 1]) / self.dt

        if smooth and len(acceleration) >= smooth_window:
            window = np.ones(smooth_window) / smooth_window
            acceleration[:, 0] = np.convolve(acceleration[:, 0], window, mode='same')
            acceleration[:, 1] = np.convolve(acceleration[:, 1], window, mode='same')

        return acceleration

    def calculate_speed(self, velocity: np.ndarray) -> np.ndarray:
        """
        Calculate scalar speed from velocity vector.

        Args:
            velocity: Array of shape (n, 2) with (vx, vy)

        Returns:
            Speed array of shape (n,)
        """
        return np.sqrt(velocity[:, 0]**2 + velocity[:, 1]**2)

    def detect_peaks(
        self,
        signal: np.ndarray,
        height: Optional[float] = None,
        distance: Optional[int] = None,
        prominence: Optional[float] = None
    ) -> Tuple[np.ndarray, Dict]:
        """
        Detect peaks in a signal using scipy's find_peaks.

        Args:
            signal: 1D signal array
            height: Minimum peak height
            distance: Minimum number of samples between peaks
            prominence: Peak prominence

        Returns:
            Tuple of (peak_indices, peak_properties)
        """
        if len(signal) < 3:
            return np.array([]), {}

        peaks, properties = signal.find_peaks(
            signal,
            height=height,
            distance=distance,
            prominence=prominence
        )

        return peaks, properties

    def analyze_trajectory(
        self,
        trajectory: np.ndarray,
        smooth: bool = True,
        peak_detection: bool = True,
        min_peak_height: float = 0.1,
        min_peak_distance: int = 5
    ) -> TrajectoryMetrics:
        """
        Perform complete trajectory analysis.

        Args:
            trajectory: Array of shape (n, 2) with x, y coordinates
            smooth: Whether to smooth the trajectory
            peak_detection: Whether to detect peaks in speed
            min_peak_height: Minimum peak height for detection
            min_peak_distance: Minimum samples between peaks

        Returns:
            TrajectoryMetrics object with all calculated metrics
        """
        if len(trajectory) == 0:
            return TrajectoryMetrics(
                position=np.array([]),
                velocity=np.array([]),
                acceleration=np.array([]),
                speed=np.array([]),
                displacement=np.array([]),
                peak_indices=[],
                peak_times=[],
                peak_values=[],
                x_range=(0, 0),
                y_range=(0, 0),
                total_distance=0
            )

        # Smooth trajectory if requested
        if smooth:
            position = self.smooth_trajectory(trajectory)
        else:
            position = trajectory.copy()

        # Calculate velocity and acceleration
        velocity = self.calculate_velocity(position)
        acceleration = self.calculate_acceleration(velocity)
        speed = self.calculate_speed(velocity)

        # Calculate displacement from start
        displacement = np.sqrt(
            (position[:, 0] - position[0, 0])**2 +
            (position[:, 1] - position[0, 1])**2
        )

        # Detect peaks in speed
        if peak_detection and len(speed) > 3:
            peak_indices, _ = self.detect_peaks(
                speed,
                height=min_peak_height,
                distance=min_peak_distance
            )
            peak_times = [i / self.fps for i in peak_indices]
            peak_values = [float(speed[i]) for i in peak_indices]
        else:
            peak_indices = []
            peak_times = []
            peak_values = []

        # Calculate range of motion
        x_range = (float(np.min(position[:, 0])), float(np.max(position[:, 0])))
        y_range = (float(np.min(position[:, 1])), float(np.max(position[:, 1])))

        # Calculate total path distance
        diffs = np.diff(position, axis=0)
        total_distance = float(np.sum(np.sqrt(diffs[:, 0]**2 + diffs[:, 1]**2)))

        return TrajectoryMetrics(
            position=position,
            velocity=velocity,
            acceleration=acceleration,
            speed=speed,
            displacement=displacement,
            peak_indices=peak_indices,
            peak_times=peak_times,
            peak_values=peak_values,
            x_range=x_range,
            y_range=y_range,
            total_distance=total_distance
        )

    @staticmethod
    def calculate_angle(p1: np.ndarray, p2: np.ndarray, p3: np.ndarray) -> float:
        """
        Calculate angle between three points (p1-p2-p3, with p2 as vertex).

        Args:
            p1: First point [x, y]
            p2: Vertex point [x, y]
            p3: Third point [x, y]

        Returns:
            Angle in degrees (0-180)
        """
        # Vectors from vertex
        v1 = p1 - p2
        v2 = p3 - p2

        # Calculate angle using dot product
        cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-10)
        cos_angle = np.clip(cos_angle, -1, 1)

        return float(np.degrees(np.arccos(cos_angle)))

    def calculate_joint_angle_over_time(
        self,
        frame_keypoints: List[FrameKeypoints],
        landmark_indices: Tuple[int, int, int]
    ) -> np.ndarray:
        """
        Calculate a joint angle over time.

        Args:
            frame_keypoints: List of FrameKeypoints
            landmark_indices: Tuple of (proximal, joint, distal) landmark indices

        Returns:
            Array of angles in degrees
        """
        angles = []

        for frame_kp in frame_keypoints:
            p1 = frame_kp.get_keypoint(landmark_indices[0])
            p2 = frame_kp.get_keypoint(landmark_indices[1])
            p3 = frame_kp.get_keypoint(landmark_indices[2])

            if p1 and p2 and p3:
                if all(kp.visibility > 0.3 for kp in [p1, p2, p3]):
                    angle = self.calculate_angle(
                        np.array([p1.x, p1.y]),
                        np.array([p2.x, p2.y]),
                        np.array([p3.x, p3.y])
                    )
                    angles.append(angle)

        return np.array(angles)

    def calculate_stability(
        self,
        trajectory: np.ndarray,
        use_velocity: bool = True
    ) -> Dict[str, float]:
        """
        Calculate stability metrics for a trajectory.

        Args:
            trajectory: Array of shape (n, 2)
            use_velocity: If True, analyze velocity stability too

        Returns:
            Dict with stability metrics:
            - position_variance: Variance of position
            - position_std: Standard deviation of position
            - velocity_variance: Variance of velocity (if use_velocity)
            - velocity_std: Standard deviation of velocity (if use_velocity)
        """
        stability = {}

        # Position stability
        position_variance = np.var(trajectory, axis=0)
        position_std = np.std(trajectory, axis=0)

        stability['position_variance'] = {
            'x': float(position_variance[0]),
            'y': float(position_variance[1])
        }
        stability['position_std'] = {
            'x': float(position_std[0]),
            'y': float(position_std[1])
        }

        # Velocity stability
        if use_velocity and len(trajectory) > 2:
            velocity = self.calculate_velocity(trajectory)
            velocity_variance = np.var(velocity, axis=0)
            velocity_std = np.std(velocity, axis=0)

            stability['velocity_variance'] = {
                'x': float(velocity_variance[0]),
                'y': float(velocity_variance[1])
            }
            stability['velocity_std'] = {
                'x': float(velocity_std[0]),
                'y': float(velocity_std[1])
            }

        return stability

    def compare_trajectories(
        self,
        trajectory1: np.ndarray,
        trajectory2: np.ndarray
    ) -> Dict[str, float]:
        """
        Compare two trajectories and return similarity metrics.

        Args:
            trajectory1: First trajectory array (n1, 2)
            trajectory2: Second trajectory array (n2, 2)

        Returns:
            Dict with comparison metrics
        """
        # Interpolate to same length
        max_len = max(len(trajectory1), len(trajectory2))

        if len(trajectory1) != max_len:
            idx = np.linspace(0, len(trajectory1) - 1, max_len)
            trajectory1 = np.column_stack([
                np.interp(idx, np.arange(len(trajectory1)), trajectory1[:, 0]),
                np.interp(idx, np.arange(len(trajectory1)), trajectory1[:, 1])
            ])

        if len(trajectory2) != max_len:
            idx = np.linspace(0, len(trajectory2) - 1, max_len)
            trajectory2 = np.column_stack([
                np.interp(idx, np.arange(len(trajectory2)), trajectory2[:, 0]),
                np.interp(idx, np.arange(len(trajectory2)), trajectory2[:, 1])
            ])

        # Calculate metrics
        diff = trajectory1 - trajectory2
        mse = float(np.mean(diff**2))
        mae = float(np.mean(np.abs(diff)))
        max_error = float(np.max(np.abs(diff)))

        return {
            'mse': mse,
            'mae': mae,
            'max_error': max_error
        }
