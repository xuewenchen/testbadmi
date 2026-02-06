"""
Diagnosis Engine for Badminton Video Analysis

This module provides problem diagnosis functionality, matching detected issues
with expert-defined problem patterns and providing detailed explanations.
"""
from typing import Dict, List, Tuple
from dataclasses import dataclass, field
from enum import Enum

from .badminton_rules import Issue, Severity, IssueType


class DiagnosisCategory(Enum):
    """Categories for diagnosis"""
    GRIP_TECHNIQUE = "grip_technique"
    SWING_MECHANICS = "swing_mechanics"
    BODY_POSTURE = "body_posture"
    FOOTWORK = "footwork"
    TIMING_COORDINATION = "timing_coordination"
    PREPARATION = "preparation"
    MENTAL_FOCUS = "mental_focus"


@dataclass
class Diagnosis:
    """
    Detailed diagnosis of a detected issue.

    Provides explanation, causes, and consequences of each issue.
    """
    type: str
    category: str
    problem: str
    explanation: str
    causes: List[str]
    consequences: List[str]
    severity: str
    fix_difficulty: str  # easy, medium, hard
    estimated_time: str  # e.g., "1-2周", "3-4周"
    related_issues: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "category": self.category,
            "problem": self.problem,
            "explanation": self.explanation,
            "causes": self.causes,
            "consequences": self.consequences,
            "severity": self.severity,
            "fix_difficulty": self.fix_difficulty,
            "estimated_time": self.estimated_time,
            "related_issues": self.related_issues
        }


class DiagnosisEngine:
    """
    Engine for generating detailed diagnoses of badminton technique issues.

    This engine takes detected issues from the rules engine and provides
    detailed explanations, causes, and consequences for each issue.
    """

    # Knowledge base for diagnosis explanations
    DIAGNOSIS_KNOWLEDGE = {
        IssueType.GRIP.value: {
            "problem": "握拍角度偏差",
            "explanation": "正确的握拍角度是稳定击球的基础。握拍时，虎口应正对拍柄窄面，手指自然贴合拍柄，形成牢固但不过紧的握持。",
            "causes": [
                "握拍过紧或过松",
                "虎口位置不正确",
                "手指在拍柄上的分布不均",
                "习惯性错误姿势"
            ],
            "consequences": [
                "击球方向控制不准",
                "发力不充分",
                "手腕动作受限",
                "容易造成手腕受伤"
            ],
            "fix_difficulty": "easy",
            "estimated_time": "1-2周",
            "related_issues": ["挥拍路径", "发力顺序"]
        },
        IssueType.SWING_PATH.value: {
            "problem": "挥拍路径不正确",
            "explanation": "正确的挥拍路径应是一条流畅的弧线，从准备位置开始，经过最高点，到达击球点。挥拍弧度过小会导致发力不充分。",
            "causes": [
                "挥拍时手臂弯曲度过大",
                "挥拍起点和终点距离过短",
                "没有充分利用大臂带动小臂",
                "击球点判断不准"
            ],
            "consequences": [
                "击球力量不足",
                "球路控制不准确",
                "动作不连贯",
                "影响下一拍的准备"
            ],
            "fix_difficulty": "medium",
            "estimated_time": "2-3周",
            "related_issues": ["发力顺序", "转体幅度"]
        },
        IssueType.SWING_POWER.value: {
            "problem": "发力顺序不正确",
            "explanation": "正确的发力顺序是：肩膀→手肘→手腕。这个'鞭打'动作能够让力量从身体核心传递到拍面，产生最大的击球力量。",
            "causes": [
                "同时使用多个关节发力",
                "发力顺序颠倒（手腕先发力）",
                "肩部活动度不足",
                "动作协调性差"
            ],
            "consequences": [
                "击球力量大大减弱",
                "动作不协调",
                "容易疲劳",
                "无法打出高质量球路"
            ],
            "fix_difficulty": "medium",
            "estimated_time": "3-4周",
            "related_issues": ["挥拍路径", "转体幅度"]
        },
        IssueType.SWING_TIMING.value: {
            "problem": "挥拍时机把握不准",
            "explanation": "准确的击球时机是打出高质量球的关键。需要在球到达最佳击球位置时，拍面正好接触球体。",
            "causes": [
                "预判能力不足",
                "启动时间过早或过晚",
                "挥拍速度不合适",
                "注意力不集中"
            ],
            "consequences": [
                "击球点不准确",
                "失误率高",
                "无法应对快速来球",
                "被动局面增多"
            ],
            "fix_difficulty": "hard",
            "estimated_time": "4-6周",
            "related_issues": ["准备姿势", "身体平衡"]
        },
        IssueType.POSTURE_KNEES.value: {
            "problem": "膝关节弯曲度不合理",
            "explanation": "适度的膝关节弯曲（130-150度）能够保持身体重心的稳定，同时为快速移动和爆发性发力做好准备。",
            "causes": [
                "下肢力量不足",
                "不良的站立习惯",
                "疲劳导致姿势变形",
                "缺乏正确的步法训练"
            ],
            "consequences": [
                "移动速度慢",
                "重心不稳",
                "爆发力不足",
                "膝关节容易受伤"
            ],
            "fix_difficulty": "medium",
            "estimated_time": "2-4周",
            "related_issues": ["站位宽度", "身体平衡"]
        },
        IssueType.POSTURE_ROTATION.value: {
            "problem": "转体幅度不足",
            "explanation": "充分的转体能够将腰腹部的力量传递到手臂，增加击球力量。转体应伴随挥拍动作，形成协调的力量传递链。",
            "causes": [
                "腰部柔韧性差",
                "核心力量不足",
                "过于依赖手臂发力",
                "动作不协调"
            ],
            "consequences": [
                "击球力量不足",
                "动作不美观",
                "容易造成肩部疲劳",
                "无法应对高难度球路"
            ],
            "fix_difficulty": "medium",
            "estimated_time": "3-4周",
            "related_issues": ["发力顺序", "挥拍路径"]
        },
        IssueType.POSTURE_BALANCE.value: {
            "problem": "身体平衡不稳定",
            "explanation": "稳定的身体平衡是准确击球的基础。击球时应保持重心稳定，避免不必要的晃动。",
            "causes": [
                "膝关节弯曲度不合理",
                "站位不当",
                "核心力量不足",
                "击球时用力过猛"
            ],
            "consequences": [
                "击球精度差",
                "容易失误",
                "恢复慢",
                "下一拍准备不充分"
            ],
            "fix_difficulty": "medium",
            "estimated_time": "2-3周",
            "related_issues": ["站位宽度", "膝关节弯曲"]
        },
        IssueType.POSTURE_STANCE.value: {
            "problem": "站位宽度不当",
            "explanation": "合理的站位宽度（约与肩同宽）能够在保持稳定的同时确保灵活性。过窄影响稳定，过宽影响移动。",
            "causes": [
                "对合理站位缺乏认识",
                "习惯性站位偏差",
                "身体条件限制",
                "疲劳导致站位变形"
            ],
            "consequences": [
                "稳定性不足或灵活性差",
                "移动速度受影响",
                "发力效果降低",
                "容易疲劳"
            ],
            "fix_difficulty": "easy",
            "estimated_time": "1-2周",
            "related_issues": ["身体平衡", "膝关节弯曲"]
        },
        IssueType.PREPARATION.value: {
            "problem": "准备姿势不充分",
            "explanation": "良好的准备姿势（双手抬起、膝盖微曲、重心略低）能够让你快速应对各种来球，减少反应时间。",
            "causes": [
                "注意力不集中",
                "疲劳导致松懈",
                "对来球预判错误",
                "习惯性放松"
            ],
            "consequences": [
                "启动慢",
                "被动局面增多",
                "容易失误",
                "无法应对突然变线"
            ],
            "fix_difficulty": "easy",
            "estimated_time": "1-2周",
            "related_issues": ["身体平衡", "挥拍时机"]
        },
        IssueType.FOLLOW_THROUGH.value: {
            "problem": "随挥动作不完整",
            "explanation": "完整的随挥动作能够确保力量充分传递，同时为下一拍做好准备。随挥应自然流畅，不应突然停顿。",
            "causes": [
                "对随挥重要性认识不足",
                "急于恢复准备姿势",
                "挥拍速度过快",
                "动作不协调"
            ],
            "consequences": [
                "力量发挥不充分",
                "动作不连贯",
                "下一拍准备不充分",
                "容易造成运动损伤"
            ],
            "fix_difficulty": "easy",
            "estimated_time": "1-2周",
            "related_issues": ["挥拍路径", "发力顺序"]
        }
    }

    def __init__(self):
        """Initialize the diagnosis engine"""
        self.issue_cache = {}

    def diagnose_issues(self, issues: List[Issue]) -> List[Diagnosis]:
        """
        Generate detailed diagnoses for detected issues.

        Args:
            issues: List of detected issues from rules engine

        Returns:
            List of detailed Diagnosis objects
        """
        diagnoses = []

        for issue in issues:
            # Create detailed diagnosis for each issue
            diagnosis = self.create_diagnosis(issue)
            if diagnosis:
                diagnoses.append(diagnosis)

        return diagnoses

    def create_diagnosis(self, issue: Issue) -> Diagnosis:
        """
        Create a detailed diagnosis for a single issue.

        Args:
            issue: Issue to diagnose

        Returns:
            Diagnosis object with detailed information
        """
        # Get knowledge base entry for this issue type
        knowledge = self.DIAGNOSIS_KNOWLEDGE.get(issue.type)

        if not knowledge:
            # Fallback for unknown issue types
            return Diagnosis(
                type=issue.type,
                category=issue.category,
                problem=issue.problem,
                explanation="此问题需要进一步分析",
                causes=["原因待分析"],
                consequences=["影响待评估"],
                severity=issue.severity,
                fix_difficulty="medium",
                estimated_time="2-4周"
            )

        return Diagnosis(
            type=issue.type,
            category=issue.category,
            problem=knowledge["problem"],
            explanation=knowledge["explanation"],
            causes=knowledge["causes"],
            consequences=knowledge["consequences"],
            severity=issue.severity,
            fix_difficulty=knowledge["fix_difficulty"],
            estimated_time=knowledge["estimated_time"],
            related_issues=knowledge["related_issues"]
        )

    def categorize_diagnoses(self, diagnoses: List[Diagnosis]) -> Dict[str, List[Diagnosis]]:
        """
        Categorize diagnoses by category for easier review.

        Args:
            diagnoses: List of diagnoses

        Returns:
            Dict mapping category names to diagnosis lists
        """
        categories = {}

        for diagnosis in diagnoses:
            if diagnosis.category not in categories:
                categories[diagnosis.category] = []
            categories[diagnosis.category].append(diagnosis)

        return categories

    def prioritize_diagnoses(self, diagnoses: List[Diagnosis]) -> List[Diagnosis]:
        """
        Prioritize diagnoses based on severity and fix difficulty.

        Args:
            diagnoses: List of diagnoses

        Returns:
            Sorted list of diagnoses (highest priority first)
        """
        severity_priority = {
            Severity.HIGH.value: 3,
            Severity.MEDIUM.value: 2,
            Severity.LOW.value: 1
        }

        difficulty_priority = {
            "easy": 1,
            "medium": 2,
            "hard": 3
        }

        # Sort by severity (high first), then by difficulty (easy first)
        sorted_diagnoses = sorted(
            diagnoses,
            key=lambda d: (
                -severity_priority.get(d.severity, 0),
                difficulty_priority.get(d.fix_difficulty, 2)
            )
        )

        return sorted_diagnoses

    def get_fix_priority_order(self, diagnoses: List[Diagnosis]) -> List[str]:
        """
        Get recommended order for fixing issues.

        Recommends fixing high severity issues first, and easy fixes
        before hard ones.

        Args:
            diagnoses: List of diagnoses

        Returns:
            List of issue types in recommended fix order
        """
        prioritized = self.prioritize_diagnoses(diagnoses)
        return [d.type for d in prioritized]

    def estimate_total_improvement_time(self, diagnoses: List[Diagnosis]) -> str:
        """
        Estimate total time needed to address all issues.

        Args:
            diagnoses: List of diagnoses

        Returns:
            Estimated time as string (e.g., "4-6周")
        """
        # Get estimated times for all diagnoses
        time_ranges = []

        for diagnosis in diagnoses:
            time_str = diagnosis.estimated_time
            if "-" in time_str:
                # Extract range
                parts = time_str.split("-")
                try:
                    start = int(parts[0].replace("周", ""))
                    end = int(parts[1].replace("周", ""))
                    time_ranges.append((start, end))
                except ValueError:
                    pass
            elif time_str.endswith("周"):
                try:
                    weeks = int(time_str.replace("周", ""))
                    time_ranges.append((weeks, weeks))
                except ValueError:
                    pass

        if not time_ranges:
            return "2-4周"

        # Sum up the ranges (add up minimums and maximums)
        total_min = sum(r[0] for r in time_ranges)
        total_max = sum(r[1] for r in time_ranges)

        # Adjust for overlapping fixes (issues can be worked on simultaneously)
        overlap_factor = 0.6  # Assume 40% overlap
        total_min = int(total_min * overlap_factor)
        total_max = int(total_max * overlap_factor)

        # Round to nearest week
        total_min = max(total_min, 2)
        total_max = max(total_max, 4)

        return f"{total_min}-{total_max}周"

    def generate_diagnostic_report(
        self,
        diagnoses: List[Diagnosis],
        overall_score: float
    ) -> Dict:
        """
        Generate a comprehensive diagnostic report.

        Args:
            diagnoses: List of diagnoses
            overall_score: Overall technical score

        Returns:
            Complete diagnostic report
        """
        # Categorize and prioritize diagnoses
        categories = self.categorize_diagnoses(diagnoses)
        prioritized = self.prioritize_diagnoses(diagnoses)
        fix_order = self.get_fix_priority_order(diagnoses)
        total_time = self.estimate_total_improvement_time(diagnoses)

        # Count by severity
        severity_counts = {}
        for d in diagnoses:
            severity_counts[d.severity] = severity_counts.get(d.severity, 0) + 1

        return {
            "overall_score": overall_score,
            "total_issues": len(diagnoses),
            "severity_breakdown": severity_counts,
            "categories": {cat: [d.to_dict() for d in cat_diags] for cat, cat_diags in categories.items()},
            "prioritized_diagnoses": [d.to_dict() for d in prioritized],
            "recommended_fix_order": fix_order,
            "estimated_improvement_time": total_time,
            "summary": self.generate_diagnostic_summary(diagnoses, overall_score, total_time)
        }

    def generate_diagnostic_summary(
        self,
        diagnoses: List[Diagnosis],
        overall_score: float,
        total_time: str
    ) -> str:
        """
        Generate a human-readable diagnostic summary.

        Args:
            diagnoses: List of diagnoses
            overall_score: Overall technical score
            total_time: Estimated improvement time

        Returns:
            Summary string
        """
        if not diagnoses:
            return f"技术动作整体表现良好，评分{overall_score:.1f}分。继续保持！"

        # Get top priority issues
        prioritized = self.prioritize_diagnoses(diagnoses)
        top_issues = prioritized[:3]

        summary_parts = []

        # Overall assessment
        if overall_score >= 80:
            summary_parts.append("技术基础较好，主要问题集中在细节优化。")
        elif overall_score >= 60:
            summary_parts.append("技术有一定基础，需要在几个关键方面进行改进。")
        else:
            summary_parts.append("技术动作需要系统性改进，建议从基础动作开始练习。")

        # Top issues
        if top_issues:
            issues_str = "、".join([d.category for d in top_issues])
            summary_parts.append(f"主要问题包括：{issues_str}。")

        # Improvement plan
        summary_parts.append(f"预计需要{total_time}的系统训练可明显改善。")

        return "".join(summary_parts)
