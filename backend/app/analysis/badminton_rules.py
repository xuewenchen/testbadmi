"""
Badminton Rules Engine

This module implements the rules-based analysis engine for badminton technique evaluation.
It contains expert-defined rules for evaluating various aspects of badminton technique including:
- Grip analysis
- Swing analysis
- Body posture analysis
- Timing and coordination
"""
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from .pose_detector import FrameKeypoints, Keypoint
from .trajectory_analyzer import TrajectoryAnalyzer


class Severity(Enum):
    """Severity levels for detected issues"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class IssueType(Enum):
    """Types of issues that can be detected"""
    GRIP = "grip"
    SWING_PATH = "swing_path"
    SWING_POWER = "swing_power"
    SWING_TIMING = "swing_timing"
    POSTURE_KNEES = "posture_knees"
    POSTURE_ROTATION = "posture_rotation"
    POSTURE_BALANCE = "posture_balance"
    POSTURE_STANCE = "posture_stance"
    PREPARATION = "preparation"
    FOLLOW_THROUGH = "follow_through"


@dataclass
class Issue:
    """Represents a detected issue with the player's technique"""
    type: str
    category: str
    problem: str
    severity: str
    score_impact: float  # How much this issue affects overall score (0-100)
    timestamp: Optional[str] = None  # Time range where issue occurs
    details: Optional[Dict] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AnalysisResult:
    """Complete analysis result for a video"""
    overall_score: float  # 0-100
    issues: List[Issue]
    metrics: Dict[str, float]
    recommendations: List[str]
    summary: str

    def to_dict(self) -> dict:
        return {
            "overall_score": self.overall_score,
            "issues": [issue.to_dict() for issue in self.issues],
            "metrics": self.metrics,
            "recommendations": self.recommendations,
            "summary": self.summary
        }


class BadmintonRulesEngine:
    """
    Rules-based analysis engine for badminton technique.

    This engine evaluates a player's technique based on expert-defined rules
    for various aspects of badminton play.

    MediaPipe landmark indices used:
    - 11, 12: Shoulders (左/右肩)
    - 13, 14: Elbows (左/右手肘)
    - 15, 16: Wrists (左/右手腕)
    - 23, 24: Hips (左/右臀)
    - 25, 26: Knees (左/右膝盖)
    - 27, 28: Ankles (左/右脚踝)
    """

    def __init__(self, fps: float = 30.0):
        """
        Initialize the rules engine.

        Args:
            fps: Video frame rate
        """
        self.fps = fps
        self.analyzer = TrajectoryAnalyzer(fps)

        # Rule thresholds - can be adjusted based on expert feedback
        self.thresholds = {
            # Grip analysis
            'grip_angle_standard': 15,  # degrees
            'grip_angle_needs_improvement': 30,  # degrees

            # Swing analysis
            'swing_arc_min_standard': 120,  # degrees
            'swing_arc_min_improvement': 90,  # degrees
            'swing_arc_max': 180,  # degrees

            # Power sequence timing (seconds)
            'power_sequence_delay_min': 0.05,
            'power_sequence_delay_max': 0.15,

            # Knee angle (degrees)
            'knee_angle_optimal_min': 130,
            'knee_angle_optimal_max': 150,
            'knee_angle_too_high': 160,
            'knee_angle_too_low': 120,

            # Body rotation (degrees)
            'body_rotation_min': 30,
            'body_rotation_max': 60,
            'body_rotation_too_low': 20,

            # Balance stability (variance as percentage of screen width)
            'balance_good': 0.05,
            'balance_fair': 0.10,
            'balance_poor': 0.15,

            # Stance width (relative to height estimate)
            'stance_width_min': 0.8,
            'stance_width_max': 1.2,

            # Hit point height (for overhead shots)
            'hit_point_above_head_min': 0.05,  # relative to body height
        }

    def analyze_video(
        self,
        frame_keypoints: List[FrameKeypoints],
        video_metadata: Dict
    ) -> AnalysisResult:
        """
        Perform complete analysis of a badminton video.

        Args:
            frame_keypoints: List of keypoints for each frame
            video_metadata: Video metadata (fps, duration, etc.)

        Returns:
            AnalysisResult with all findings
        """
        issues = []
        metrics = {}

        # Run various analysis modules
        grip_issues = self.analyze_grip(frame_keypoints)
        issues.extend(grip_issues)

        swing_issues, swing_metrics = self.analyze_swing(frame_keypoints)
        issues.extend(swing_issues)
        metrics.update(swing_metrics)

        posture_issues, posture_metrics = self.analyze_posture(frame_keypoints)
        issues.extend(posture_issues)
        metrics.update(posture_metrics)

        timing_issues, timing_metrics = self.analyze_timing(frame_keypoints)
        issues.extend(timing_issues)
        metrics.update(timing_metrics)

        # Calculate overall score
        overall_score = self.calculate_overall_score(issues)

        # Generate recommendations
        recommendations = self.generate_recommendations(issues)

        # Generate summary
        summary = self.generate_summary(issues, overall_score)

        return AnalysisResult(
            overall_score=overall_score,
            issues=issues,
            metrics=metrics,
            recommendations=recommendations,
            summary=summary
        )

    def analyze_grip(self, frame_keypoints: List[FrameKeypoints]) -> List[Issue]:
        """
        Analyze grip technique based on wrist, elbow, and shoulder angles.

        Returns:
            List of detected grip-related issues
        """
        issues = []
        grip_angles = []

        # Analyze wrist-forearm angle for both arms
        for frame_kp in frame_keypoints:
            # Check right arm grip (shoulder 12, elbow 14, wrist 16)
            right_shoulder = frame_kp.get_keypoint(12)
            right_elbow = frame_kp.get_keypoint(14)
            right_wrist = frame_kp.get_keypoint(16)

            # Check left arm grip (shoulder 11, elbow 13, wrist 15)
            left_shoulder = frame_kp.get_keypoint(11)
            left_elbow = frame_kp.get_keypoint(13)
            left_wrist = frame_kp.get_keypoint(15)

            # Calculate grip angle for dominant arm (usually right)
            # This is a simplified check - in reality, grip angle is complex
            if right_wrist and right_elbow and right_shoulder:
                # Check wrist rotation (using forearm alignment)
                if right_wrist.visibility > 0.5 and right_elbow.visibility > 0.5:
                    # Calculate wrist pronation/supination angle
                    # Simplified: check if wrist is aligned with forearm
                    angle = self.analyzer.calculate_angle(
                        np.array([right_shoulder.x, right_shoulder.y]),
                        np.array([right_elbow.x, right_elbow.y]),
                        np.array([right_wrist.x, right_wrist.y])
                    )
                    grip_angles.append(angle)

        if grip_angles:
            avg_grip_angle = np.mean(grip_angles)

            # Check grip angle deviations
            if avg_grip_angle > 180:
                avg_grip_angle = 360 - avg_grip_angle

            deviation = abs(avg_grip_angle - 180) if avg_grip_angle > 150 else avg_grip_angle

            if deviation > self.thresholds['grip_angle_needs_improvement']:
                issues.append(Issue(
                    type=IssueType.GRIP.value,
                    category="握拍",
                    problem=f"握拍角度偏差较大 ({deviation:.1f}°)，可能导致击球不稳定",
                    severity=Severity.MEDIUM.value,
                    score_impact=10,
                    details={"grip_angle": avg_grip_angle, "deviation": deviation}
                ))
            elif deviation > self.thresholds['grip_angle_standard']:
                issues.append(Issue(
                    type=IssueType.GRIP.value,
                    category="握拍",
                    problem=f"握拍角度可优化 ({deviation:.1f}°)",
                    severity=Severity.LOW.value,
                    score_impact=5,
                    details={"grip_angle": avg_grip_angle, "deviation": deviation}
                ))

        return issues

    def analyze_swing(self, frame_keypoints: List[FrameKeypoints]) -> Tuple[List[Issue], Dict]:
        """
        Analyze swing technique including swing arc, power sequence, and speed.

        Returns:
            Tuple of (issues list, metrics dict)
        """
        issues = []
        metrics = {}

        # Extract wrist trajectories for both arms
        right_wrist_trajectory = self.extract_trajectory(frame_keypoints, 16)
        left_wrist_trajectory = self.extract_trajectory(frame_keypoints, 15)

        # Determine dominant arm (usually the one with more movement)
        right_movement = 0
        left_movement = 0

        if len(right_wrist_trajectory) > 1:
            right_movement = np.sum(np.diff(right_wrist_trajectory, axis=0)**2)
        if len(left_wrist_trajectory) > 1:
            left_movement = np.sum(np.diff(left_wrist_trajectory, axis=0)**2)

        dominant_trajectory = right_wrist_trajectory if right_movement >= left_movement else left_wrist_trajectory
        dominant_index = 16 if right_movement >= left_movement else 15

        # Extract elbow trajectory for power sequence analysis
        dominant_elbow = self.extract_trajectory(frame_keypoints, 14 if dominant_index == 16 else 13)

        # Extract shoulder trajectory
        dominant_shoulder = self.extract_trajectory(frame_keypoints, 12 if dominant_index == 16 else 11)

        if len(dominant_trajectory) > 5:
            # Analyze swing arc
            arc_analysis = self.analyze_swing_arc(dominant_trajectory, frame_keypoints)
            issues.extend(arc_analysis['issues'])
            metrics.update(arc_analysis['metrics'])

            # Analyze power sequence
            if len(dominant_elbow) > 5 and len(dominant_shoulder) > 5:
                power_issues = self.analyze_power_sequence(
                    dominant_shoulder,
                    dominant_elbow,
                    dominant_trajectory,
                    frame_keypoints
                )
                issues.extend(power_issues)

        return issues, metrics

    def analyze_swing_arc(
        self,
        wrist_trajectory: np.ndarray,
        frame_keypoints: List[FrameKeypoints]
    ) -> Dict:
        """Analyze the arc of the swing"""
        issues = []
        metrics = {}

        # Analyze trajectory
        trajectory_metrics = self.analyzer.analyze_trajectory(wrist_trajectory, smooth=True)

        # Calculate swing arc angle (simplified)
        # Find the range of angular motion around body center
        body_center_x = 0.5  # Default center

        if frame_keypoints:
            # Get average body center
            centers = []
            for fk in frame_keypoints:
                shoulder_l = fk.get_keypoint(11)
                shoulder_r = fk.get_keypoint(12)
                hip_l = fk.get_keypoint(23)
                hip_r = fk.get_keypoint(24)

                valid = [p for p in [shoulder_l, shoulder_r, hip_l, hip_r] if p and p.visibility > 0.3]
                if valid:
                    centers.append(np.mean([[p.x, p.y] for p in valid], axis=0))

            if centers:
                body_center_x = np.mean(centers, axis=0)[0]

        # Calculate angles from body center to wrist
        angles = []
        for point in wrist_trajectory:
            dx = point[0] - body_center_x
            dy = point[1] - 0.5  # Use vertical center as reference
            angle = np.degrees(np.arctan2(dy, dx))
            angles.append(angle)

        if len(angles) > 10:
            angle_range = np.max(angles) - np.min(angles)

            metrics['swing_arc_angle'] = float(angle_range)
            metrics['swing_speed_max'] = float(np.max(trajectory_metrics.speed)) if len(trajectory_metrics.speed) > 0 else 0
            metrics['swing_speed_avg'] = float(np.mean(trajectory_metrics.speed)) if len(trajectory_metrics.speed) > 0 else 0

            # Check swing arc
            if angle_range < self.thresholds['swing_arc_min_improvement']:
                issues.append(Issue(
                    type=IssueType.SWING_PATH.value,
                    category="挥拍路径",
                    problem=f"挥拍弧度偏小 ({angle_range:.1f}°)，发力不充分",
                    severity=Severity.HIGH.value,
                    score_impact=20,
                    details={"arc_angle": angle_range, "threshold": self.thresholds['swing_arc_min_standard']}
                ))
            elif angle_range < self.thresholds['swing_arc_min_standard']:
                issues.append(Issue(
                    type=IssueType.SWING_PATH.value,
                    category="挥拍路径",
                    problem=f"挥拍弧度可增加 ({angle_range:.1f}°)，可提高发力效率",
                    severity=Severity.MEDIUM.value,
                    score_impact=10,
                    details={"arc_angle": angle_range, "threshold": self.thresholds['swing_arc_min_standard']}
                ))

        return {"issues": issues, "metrics": metrics}

    def analyze_power_sequence(
        self,
        shoulder_trajectory: np.ndarray,
        elbow_trajectory: np.ndarray,
        wrist_trajectory: np.ndarray,
        frame_keypoints: List[FrameKeypoints]
    ) -> List[Issue]:
        """
        Analyze the power generation sequence (shoulder -> elbow -> wrist).

        Returns:
            List of power sequence issues
        """
        issues = []

        # Calculate speeds
        shoulder_speed = self.analyzer.calculate_speed(
            self.analyzer.calculate_velocity(shoulder_trajectory)
        )
        elbow_speed = self.analyzer.calculate_speed(
            self.analyzer.calculate_velocity(elbow_trajectory)
        )
        wrist_speed = self.analyzer.calculate_speed(
            self.analyzer.calculate_velocity(wrist_trajectory)
        )

        # Find peak times
        if len(shoulder_speed) > 3 and len(elbow_speed) > 3 and len(wrist_speed) > 3:
            shoulder_peaks = self.analyzer.detect_peaks(shoulder_speed, distance=3)[0]
            elbow_peaks = self.analyzer.detect_peaks(elbow_speed, distance=3)[0]
            wrist_peaks = self.analyzer.detect_peaks(wrist_speed, distance=3)[0]

            if len(shoulder_peaks) > 0 and len(elbow_peaks) > 0 and len(wrist_peaks) > 0:
                # Use the main peaks (highest)
                t_shoulder = shoulder_peaks[np.argmax(shoulder_speed[shoulder_peaks])] / self.fps
                t_elbow = elbow_peaks[np.argmax(elbow_speed[elbow_peaks])] / self.fps
                t_wrist = wrist_peaks[np.argmax(wrist_speed[wrist_peaks])] / self.fps

                # Check sequence
                if t_shoulder <= t_elbow <= t_wrist:
                    delay_1 = t_elbow - t_shoulder
                    delay_2 = t_wrist - t_elbow

                    # Check if delays are within optimal range
                    if not (self.thresholds['power_sequence_delay_min'] <= delay_1 <= self.thresholds['power_sequence_delay_max'] and
                            self.thresholds['power_sequence_delay_min'] <= delay_2 <= self.thresholds['power_sequence_delay_max']):
                        issues.append(Issue(
                            type=IssueType.SWING_POWER.value,
                            category="发力顺序",
                            problem=f"发力节奏可优化，建议调整肩肘腕的发力间隔",
                            severity=Severity.LOW.value,
                            score_impact=5,
                            details={
                                "t_shoulder": t_shoulder,
                                "t_elbow": t_elbow,
                                "t_wrist": t_wrist
                            }
                        ))
                else:
                    issues.append(Issue(
                        type=IssueType.SWING_POWER.value,
                        category="发力顺序",
                        problem="发力顺序不正确，应遵循'大臂带动小臂，小臂带动手腕'的原则",
                        severity=Severity.HIGH.value,
                        score_impact=25,
                        details={
                            "sequence": f"shoulder({t_shoulder:.2f}s) -> elbow({t_elbow:.2f}s) -> wrist({t_wrist:.2f}s)"
                        }
                    ))

        return issues

    def analyze_posture(self, frame_keypoints: List[FrameKeypoints]) -> Tuple[List[Issue], Dict]:
        """
        Analyze body posture including knee bend, rotation, balance, and stance.

        Returns:
            Tuple of (issues list, metrics dict)
        """
        issues = []
        metrics = {}

        # Knee angle analysis
        knee_issues, knee_metrics = self.analyze_knee_bend(frame_keypoints)
        issues.extend(knee_issues)
        metrics.update(knee_metrics)

        # Body rotation analysis
        rotation_issues, rotation_metrics = self.analyze_body_rotation(frame_keypoints)
        issues.extend(rotation_issues)
        metrics.update(rotation_metrics)

        # Balance analysis
        balance_issues, balance_metrics = self.analyze_balance(frame_keypoints)
        issues.extend(balance_issues)
        metrics.update(balance_metrics)

        # Stance analysis
        stance_issues, stance_metrics = self.analyze_stance(frame_keypoints)
        issues.extend(stance_issues)
        metrics.update(stance_metrics)

        return issues, metrics

    def analyze_knee_bend(self, frame_keypoints: List[FrameKeypoints]) -> Tuple[List[Issue], Dict]:
        """Analyze knee bend during play"""
        issues = []
        metrics = {}

        # Calculate knee angles for both legs
        left_knee_angles = self.analyzer.calculate_joint_angle_over_time(
            frame_keypoints, (23, 25, 27)  # hip, knee, ankle
        )
        right_knee_angles = self.analyzer.calculate_joint_angle_over_time(
            frame_keypoints, (24, 26, 28)
        )

        if len(left_knee_angles) > 0:
            metrics['left_knee_angle_avg'] = float(np.mean(left_knee_angles))
            metrics['left_knee_angle_min'] = float(np.min(left_knee_angles))

            min_left_angle = np.min(left_knee_angles)

            if min_left_angle < self.thresholds['knee_angle_too_low']:
                issues.append(Issue(
                    type=IssueType.POSTURE_KNEES.value,
                    category="下肢姿态",
                    problem="左膝弯曲度过大，可能影响爆发力和移动速度",
                    severity=Severity.MEDIUM.value,
                    score_impact=10,
                    details={"knee_angle": min_left_angle, "leg": "left"}
                ))
            elif min_left_angle > self.thresholds['knee_angle_too_high']:
                issues.append(Issue(
                    type=IssueType.POSTURE_KNEES.value,
                    category="下肢姿态",
                    problem="左膝弯曲度不足，重心偏高，影响稳定性",
                    severity=Severity.HIGH.value,
                    score_impact=15,
                    details={"knee_angle": min_left_angle, "leg": "left"}
                ))

        if len(right_knee_angles) > 0:
            metrics['right_knee_angle_avg'] = float(np.mean(right_knee_angles))
            metrics['right_knee_angle_min'] = float(np.min(right_knee_angles))

            min_right_angle = np.min(right_knee_angles)

            if min_right_angle < self.thresholds['knee_angle_too_low']:
                issues.append(Issue(
                    type=IssueType.POSTURE_KNEES.value,
                    category="下肢姿态",
                    problem="右膝弯曲度过大，可能影响爆发力和移动速度",
                    severity=Severity.MEDIUM.value,
                    score_impact=10,
                    details={"knee_angle": min_right_angle, "leg": "right"}
                ))
            elif min_right_angle > self.thresholds['knee_angle_too_high']:
                issues.append(Issue(
                    type=IssueType.POSTURE_KNEES.value,
                    category="下肢姿态",
                    problem="右膝弯曲度不足，重心偏高，影响稳定性",
                    severity=Severity.HIGH.value,
                    score_impact=15,
                    details={"knee_angle": min_right_angle, "leg": "right"}
                ))

        return issues, metrics

    def analyze_body_rotation(self, frame_keypoints: List[FrameKeypoints]) -> Tuple[List[Issue], Dict]:
        """Analyze body rotation during swing"""
        issues = []
        metrics = {}

        # Calculate shoulder line angle over time
        shoulder_angles = []

        for frame_kp in frame_keypoints:
            left_shoulder = frame_kp.get_keypoint(11)
            right_shoulder = frame_kp.get_keypoint(12)

            if left_shoulder and right_shoulder and left_shoulder.visibility > 0.5 and right_shoulder.visibility > 0.5:
                # Calculate angle of shoulder line relative to horizontal
                dx = right_shoulder.x - left_shoulder.x
                dy = right_shoulder.y - left_shoulder.y
                angle = np.degrees(np.arctan2(dy, dx))
                shoulder_angles.append(angle)

        if len(shoulder_angles) > 10:
            shoulder_angles = np.array(shoulder_angles)
            angle_range = np.max(shoulder_angles) - np.min(shoulder_angles)

            metrics['shoulder_rotation_range'] = float(angle_range)

            if angle_range < self.thresholds['body_rotation_too_low']:
                issues.append(Issue(
                    type=IssueType.POSTURE_ROTATION.value,
                    category="转体幅度",
                    problem=f"转体幅度不足 ({angle_range:.1f}°)，腰腹力量未充分利用",
                    severity=Severity.MEDIUM.value,
                    score_impact=10,
                    details={"rotation_angle": angle_range}
                ))
            elif angle_range < self.thresholds['body_rotation_min']:
                issues.append(Issue(
                    type=IssueType.POSTURE_ROTATION.value,
                    category="转体幅度",
                    problem="转体幅度可增加，以提升击球力量",
                    severity=Severity.LOW.value,
                    score_impact=5,
                    details={"rotation_angle": angle_range}
                ))

        return issues, metrics

    def analyze_balance(self, frame_keypoints: List[FrameKeypoints]) -> Tuple[List[Issue], Dict]:
        """Analyze balance stability"""
        issues = []
        metrics = {}

        # Calculate hip center position over time
        hip_positions = []

        for frame_kp in frame_keypoints:
            left_hip = frame_kp.get_keypoint(23)
            right_hip = frame_kp.get_keypoint(24)

            if left_hip and right_hip and left_hip.visibility > 0.5 and right_hip.visibility > 0.5:
                hip_x = (left_hip.x + right_hip.x) / 2
                hip_positions.append(hip_x)

        if len(hip_positions) > 10:
            hip_positions = np.array(hip_positions)
            variance = np.var(hip_positions)
            std = np.std(hip_positions)

            metrics['hip_stability_variance'] = float(variance)
            metrics['hip_stability_std'] = float(std)

            if variance > self.thresholds['balance_poor']:
                issues.append(Issue(
                    type=IssueType.POSTURE_BALANCE.value,
                    category="身体平衡",
                    problem="身体重心不稳定，影响击球精度",
                    severity=Severity.HIGH.value,
                    score_impact=15,
                    details={"stability_variance": variance}
                ))
            elif variance > self.thresholds['balance_fair']:
                issues.append(Issue(
                    type=IssueType.POSTURE_BALANCE.value,
                    category="身体平衡",
                    problem="身体平衡可进一步提升",
                    severity=Severity.LOW.value,
                    score_impact=5,
                    details={"stability_variance": variance}
                ))

        return issues, metrics

    def analyze_stance(self, frame_keypoints: List[FrameKeypoints]) -> Tuple[List[Issue], Dict]:
        """Analyze stance width"""
        issues = []
        metrics = {}

        # Calculate ankle distance over time
        ankle_distances = []

        for frame_kp in frame_keypoints:
            left_ankle = frame_kp.get_keypoint(27)
            right_ankle = frame_kp.get_keypoint(28)

            if left_ankle and right_ankle and left_ankle.visibility > 0.5 and right_ankle.visibility > 0.5:
                dx = left_ankle.x - right_ankle.x
                dy = left_ankle.y - right_ankle.y
                distance = np.sqrt(dx**2 + dy**2)
                ankle_distances.append(distance)

        if len(ankle_distances) > 10:
            ankle_distances = np.array(ankle_distances)
            avg_distance = np.mean(ankle_distances)

            metrics['stance_width_avg'] = float(avg_distance)

            # Estimate body height (from hip to ankle)
            hip_ankle_distance = 0.3  # Approximate ratio
            normalized_stance = avg_distance / hip_ankle_distance if hip_ankle_distance > 0 else 0

            if normalized_stance < self.thresholds['stance_width_min']:
                issues.append(Issue(
                    type=IssueType.POSTURE_STANCE.value,
                    category="站位宽度",
                    problem="站位偏窄，可能影响移动灵活性",
                    severity=Severity.LOW.value,
                    score_impact=5,
                    details={"normalized_stance": normalized_stance}
                ))
            elif normalized_stance > self.thresholds['stance_width_max']:
                issues.append(Issue(
                    type=IssueType.POSTURE_STANCE.value,
                    category="站位宽度",
                    problem="站位偏宽，可能影响爆发力",
                    severity=Severity.LOW.value,
                    score_impact=5,
                    details={"normalized_stance": normalized_stance}
                ))

        return issues, metrics

    def analyze_timing(self, frame_keypoints: List[FrameKeypoints]) -> Tuple[List[Issue], Dict]:
        """
        Analyze timing aspects including preparation and follow-through.

        Returns:
            Tuple of (issues list, metrics dict)
        """
        issues = []
        metrics = {}

        # Analyze preparation - check if player is in ready position before movement
        preparation_issues = self.analyze_preparation(frame_keypoints)
        issues.extend(preparation_issues)

        # Analyze follow-through
        follow_through_issues = self.analyze_follow_through(frame_keypoints)
        issues.extend(follow_through_issues)

        return issues, metrics

    def analyze_preparation(self, frame_keypoints: List[FrameKeypoints]) -> List[Issue]:
        """Analyze preparation before hitting"""
        issues = []

        # Check early frames for proper preparation stance
        if len(frame_keypoints) < 10:
            return issues

        early_frames = frame_keypoints[:10]

        # Check if hands are raised in ready position
        ready_positions = 0
        for frame_kp in early_frames:
            left_wrist = frame_kp.get_keypoint(15)
            right_wrist = frame_kp.get_keypoint(16)
            left_shoulder = frame_kp.get_keypoint(11)
            right_shoulder = frame_kp.get_keypoint(12)

            if left_wrist and right_wrist and left_shoulder and right_shoulder:
                # Check if wrists are around or above shoulder level
                if (left_wrist.visibility > 0.5 and right_wrist.visibility > 0.5):
                    if (left_wrist.y <= left_shoulder.y + 0.05 and
                        right_wrist.y <= right_shoulder.y + 0.05):
                        ready_positions += 1

        preparation_ratio = ready_positions / len(early_frames) if early_frames else 0

        if preparation_ratio < 0.5:
            issues.append(Issue(
                type=IssueType.PREPARATION.value,
                category="准备姿势",
                problem="准备姿势不充分，建议保持双手抬起做好准备",
                severity=Severity.MEDIUM.value,
                score_impact=10,
                details={"preparation_ratio": preparation_ratio}
            ))

        return issues

    def analyze_follow_through(self, frame_keypoints: List[FrameKeypoints]) -> List[Issue]:
        """Analyze follow-through after hitting"""
        issues = []

        # Check late frames for proper follow-through
        if len(frame_keypoints) < 10:
            return issues

        late_frames = frame_keypoints[-10:]

        # Analyze wrist deceleration in follow-through
        right_wrist_trajectory = self.extract_trajectory(late_frames, 16)
        left_wrist_trajectory = self.extract_trajectory(late_frames, 15)

        # Use the dominant arm
        dominant_trajectory = right_wrist_trajectory if len(right_wrist_trajectory) > len(left_wrist_trajectory) else left_wrist_trajectory

        if len(dominant_trajectory) > 5:
            velocity = self.analyzer.calculate_velocity(dominant_trajectory)
            speed = self.analyzer.calculate_speed(velocity)

            # Check if there's proper deceleration
            if len(speed) > 3:
                speed_decel = speed[0] - speed[-1]
                if speed_decel < 0.05:  # Very little deceleration
                    issues.append(Issue(
                        type=IssueType.FOLLOW_THROUGH.value,
                        category="随挥动作",
                        problem="随挥动作不完整，建议保持挥拍至自然结束",
                        severity=Severity.LOW.value,
                        score_impact=5,
                        details={"deceleration": speed_decel}
                    ))

        return issues

    def calculate_overall_score(self, issues: List[Issue]) -> float:
        """
        Calculate overall score from detected issues.

        Score starts at 100 and is reduced based on issue severity and impact.

        Args:
            issues: List of detected issues

        Returns:
            Overall score (0-100)
        """
        score = 100.0

        for issue in issues:
            # Apply severity multiplier
            severity_multiplier = {
                Severity.LOW.value: 1.0,
                Severity.MEDIUM.value: 1.5,
                Severity.HIGH.value: 2.0
            }

            multiplier = severity_multiplier.get(issue.severity, 1.0)
            score -= issue.score_impact * multiplier

        # Ensure score is between 0 and 100
        return max(0.0, min(100.0, score))

    def generate_recommendations(self, issues: List[Issue]) -> List[str]:
        """
        Generate recommendations based on detected issues.

        Args:
            issues: List of detected issues

        Returns:
            List of recommendation strings
        """
        recommendations = []

        # Group issues by category
        categories = {}
        for issue in issues:
            if issue.category not in categories:
                categories[issue.category] = []
            categories[issue.category].append(issue)

        # Generate recommendations for each category
        category_recommendations = {
            "挥拍路径": [
                "建议加大挥拍弧度，延长发力距离",
                "注意保持挥拍轨迹的连贯性"
            ],
            "发力顺序": [
                "练习'大臂带动小臂，小臂带动手腕'的发力顺序",
                "可进行徒手挥拍练习，体会力量传递"
            ],
            "握拍": [
                "建议检查握拍方式，确保握拍角度正确",
                "可在击球前调整握拍以适应不同来球"
            ],
            "下肢姿态": [
                "击球时膝盖应弯曲至130-150度角，形成稳定的发力支点",
                "保持膝盖微曲，随时准备快速移动"
            ],
            "转体幅度": [
                "注意转腰带动挥拍，不要只用手臂发力",
                "练习转体动作，体会腰腹力量的传递"
            ],
            "身体平衡": [
                "保持重心稳定，击球时注意身体平衡",
                "练习分腿垫步，提升身体控制能力"
            ],
            "站位宽度": [
                "保持适当的站位宽度，约与肩同宽",
                "根据击球位置灵活调整站位"
            ],
            "准备姿势": [
                "保持双手抬起，随时准备击球",
                "双脚微曲，重心略低以便快速移动"
            ],
            "随挥动作": [
                "保持挥拍动作完整，随挥至自然结束位置",
                "避免突然停顿，让挥拍自然减速"
            ]
        }

        # Add recommendations based on detected issues
        for category, category_issues in categories.items():
            if category in category_recommendations:
                # Add the most relevant recommendation for this category
                high_severity = [i for i in category_issues if i.severity == Severity.HIGH.value]
                medium_severity = [i for i in category_issues if i.severity == Severity.MEDIUM.value]

                if high_severity:
                    recommendations.append(category_recommendations[category][0])
                elif medium_severity and len(recommendations) < 5:
                    recommendations.append(category_recommendations[category][0])

        # Limit number of recommendations
        return recommendations[:6]

    def generate_summary(self, issues: List[Issue], score: float) -> str:
        """
        Generate a summary of the analysis.

        Args:
            issues: List of detected issues
            score: Overall score

        Returns:
            Summary string
        """
        # Count issues by severity
        high_count = sum(1 for i in issues if i.severity == Severity.HIGH.value)
        medium_count = sum(1 for i in issues if i.severity == Severity.MEDIUM.value)
        low_count = sum(1 for i in issues if i.severity == Severity.LOW.value)

        if score >= 80:
            level = "优秀"
        elif score >= 60:
            level = "良好"
        elif score >= 40:
            level = "一般"
        else:
            level = "需改进"

        summary = f"技术评分：{score:.1f}分（{level}）。"

        if high_count > 0:
            summary += f"发现{high_count}个主要问题，"
        if medium_count > 0:
            summary += f"{medium_count}个次要问题，"
        if low_count > 0:
            summary += f"{low_count}个细节待优化。"

        # Add focus area
        if issues:
            main_category = issues[0].category
            summary += f"建议重点改进{main_category}。"

        return summary

    def extract_trajectory(self, frame_keypoints: List[FrameKeypoints], landmark_index: int) -> np.ndarray:
        """Extract trajectory for a specific landmark"""
        points = []
        for fk in frame_keypoints:
            kp = fk.get_keypoint(landmark_index)
            if kp and kp.visibility > 0.3:
                points.append([kp.x, kp.y])
        return np.array(points) if points else np.array([])
