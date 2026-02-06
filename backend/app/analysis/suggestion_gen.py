"""
Suggestion Generation Engine for Badminton Training

This module generates personalized training plans and suggestions based on
diagnosed issues and expert knowledge.
"""
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta


class ExerciseType(Enum):
    """Types of training exercises"""
    DRILL = "drill"
    PHYSICAL = "physical"
    TECHNIQUE = "technique"
    MENTAL = "mental"
    VIDEO = "video"


class TrainingPhase(Enum):
    """Training phases"""
    PHASE_1 = "phase_1"
    PHASE_2 = "phase_2"
    PHASE_3 = "phase_3"
    PHASE_4 = "phase_4"


@dataclass
class Exercise:
    """A single training exercise"""
    name: str
    description: str
    type: str
    duration: str
    sets: Optional[int] = None
    reps: Optional[int] = None
    rest_time: Optional[str] = None
    equipment: List[str] = field(default_factory=list)
    instructions: List[str] = field(default_factory=list)
    tips: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        result = {
            "name": self.name,
            "description": self.description,
            "type": self.type,
            "duration": self.duration
        }
        if self.sets is not None:
            result["sets"] = self.sets
        if self.reps is not None:
            result["reps"] = self.reps
        if self.rest_time:
            result["rest_time"] = self.rest_time
        if self.equipment:
            result["equipment"] = self.equipment
        if self.instructions:
            result["instructions"] = self.instructions
        if self.tips:
            result["tips"] = self.tips
        return result


@dataclass
class TrainingDay:
    """Training plan for a single day"""
    day: int
    title: str
    exercises: List[Exercise]
    total_duration: str

    def to_dict(self) -> dict:
        return {
            "day": self.day,
            "title": self.title,
            "exercises": [e.to_dict() for e in self.exercises],
            "total_duration": self.total_duration
        }


@dataclass
class TrainingPhasePlan:
    """Training plan for a phase"""
    phase: str
    title: str
    description: str
    duration_weeks: int
    focus_areas: List[str]
    days: List[TrainingDay]
    goals: List[str]

    def to_dict(self) -> dict:
        return {
            "phase": self.phase,
            "title": self.title,
            "description": self.description,
            "duration_weeks": self.duration_weeks,
            "focus_areas": self.focus_areas,
            "days": [d.to_dict() for d in self.days],
            "goals": self.goals
        }


@dataclass
class TrainingPlan:
    """Complete personalized training plan"""
    phases: List[TrainingPhasePlan]
    total_weeks: int
    start_date: str
    end_date: str
    overall_goal: str
    tips: List[str]

    def to_dict(self) -> dict:
        return {
            "phases": [p.to_dict() for p in self.phases],
            "total_weeks": self.total_weeks,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "overall_goal": self.overall_goal,
            "tips": self.tips
        }


class SuggestionGenerator:
    """
    Generate personalized training suggestions and plans based on diagnosed issues.
    """

    def __init__(self):
        """Initialize the suggestion generator"""
        self.exercise_cache = {}

    def generate_suggestions(self, issues: List, diagnoses: List) -> List[str]:
        """
        Generate immediate improvement suggestions based on issues.
        """
        suggestions = []

        # Map issue types to suggestion templates
        suggestion_map = {
            "grip": [
                "建议检查握拍方式，确保虎口对准拍柄窄面",
                "握拍时保持放松，击球瞬间再握紧",
                "可以对着镜子练习正确的握拍姿势"
            ],
            "swing_path": [
                "建议加大挥拍弧度，延长发力距离",
                "注意保持挥拍轨迹的连贯性和流畅性",
                "可以徒手练习挥拍，体会正确的动作轨迹"
            ],
            "swing_power": [
                "练习'大臂带动小臂，小臂带动手腕'的发力顺序",
                "可进行徒手挥拍练习，体会力量传递过程",
                "增强核心力量，为发力提供支撑"
            ],
            "posture_knees": [
                "击球时膝盖应弯曲至130-150度角",
                "保持膝盖微曲，随时准备快速移动",
                "可以增加腿部力量训练"
            ],
            "posture_rotation": [
                "注意转腰带动挥拍，不要只用手臂发力",
                "练习转体动作，体会腰腹力量的传递",
                "可以增加腰腹柔韧性训练"
            ],
            "posture_balance": [
                "保持重心稳定，击球时注意身体平衡",
                "练习分腿垫步，提升身体控制能力",
                "可以增加平衡性训练"
            ],
            "posture_stance": [
                "保持适当的站位宽度，约与肩同宽",
                "根据击球位置灵活调整站位",
                "可以在地面标记正确站位位置"
            ],
            "preparation": [
                "保持双手抬起，随时准备击球",
                "双脚微曲，重心略低以便快速移动",
                "提高注意力，保持专注"
            ],
            "follow_through": [
                "保持挥拍动作完整，随挥至自然结束位置",
                "避免突然停顿，让挥拍自然减速",
                "可以对着镜子观察随挥动作"
            ]
        }

        # Add suggestions based on issue types
        issue_types = set()
        for issue in issues:
            issue_types.add(issue.type)

        for issue_type in issue_types:
            if issue_type in suggestion_map:
                suggestions.extend(suggestion_map[issue_type][:2])

        # Limit to 8 suggestions total
        return suggestions[:8]

    def generate_training_plan(
        self,
        diagnoses: List,
        overall_score: float,
        weeks: int = 4
    ) -> TrainingPlan:
        """
        Generate a personalized training plan.
        """
        # Determine training intensity based on score
        if overall_score < 40:
            intensity = "low"
            daily_exercises = 3
        elif overall_score < 60:
            intensity = "medium"
            daily_exercises = 4
        elif overall_score < 80:
            intensity = "high"
            daily_exercises = 5
        else:
            intensity = "advanced"
            daily_exercises = 6

        # Get relevant exercises
        relevant_exercises = []
        for diagnosis in diagnoses:
            exercises = []
            if diagnosis.type == "grip":
                exercises = [
                    Exercise(
                        name="握拍矫正练习",
                        description="反复练习正确的握拍姿势",
                        type=ExerciseType.TECHNIQUE.value,
                        duration="10分钟",
                        reps=50,
                        rest_time="每10次休息10秒",
                        equipment=["羽毛球拍"],
                        instructions=[
                            "将拍柄放在手掌虎口处",
                            "虎口正对拍柄窄面",
                            "手指自然贴合"
                        ],
                        tips=["每天坚持练习"]
                    )
                ]
            elif diagnosis.type == "swing_path":
                exercises = [
                    Exercise(
                        name="徒手挥拍练习",
                        description="不加球，专注于挥拍路径",
                        type=ExerciseType.TECHNIQUE.value,
                        duration="15分钟",
                        reps=50,
                        equipment=["羽毛球拍"],
                        instructions=[
                            "侧身站立",
                            "从低到高挥拍",
                            "完成完整的随挥"
                        ]
                    )
                ]
            elif diagnosis.type == "swing_power":
                exercises = [
                    Exercise(
                        name="鞭打动作练习",
                        description="练习大臂带动小臂",
                        type=ExerciseType.TECHNIQUE.value,
                        duration="15分钟",
                        reps=50,
                        equipment=["羽毛球拍"],
                        instructions=[
                            "先动肩，再动肘，最后动腕",
                            "感受力量传递"
                        ]
                    )
                ]
            relevant_exercises.extend(exercises)

        # Remove duplicates
        seen = set()
        unique_exercises = []
        for ex in relevant_exercises:
            if ex.name not in seen:
                seen.add(ex.name)
                unique_exercises.append(ex)

        # Create phases
        phases = []
        phase1 = TrainingPhasePlan(
            phase=TrainingPhase.PHASE_1.value,
            title="基础动作矫正",
            description="本阶段重点在于纠正基础动作",
            duration_weeks=1,
            focus_areas=["握拍", "站位"],
            days=[
                TrainingDay(
                    day=1,
                    title="训练日 - 第1天",
                    exercises=unique_exercises[:2],
                    total_duration="25分钟"
                )
            ],
            goals=["掌握正确的准备姿势", "形成规范的握拍习惯"]
        )
        phases.append(phase1)

        # Calculate dates
        start_date = datetime.now()
        end_date = start_date + timedelta(weeks=weeks)

        # Generate overall goal
        goal = self.generate_overall_goal(diagnoses, overall_score)

        # Generate general tips
        tips = [
            "训练前务必做好热身",
            "动作质量比数量更重要",
            "每2周进行一次技术检查",
            "保持充足的休息"
        ]

        return TrainingPlan(
            phases=phases,
            total_weeks=weeks,
            start_date=start_date.strftime("%Y-%m-%d"),
            end_date=end_date.strftime("%Y-%m-%d"),
            overall_goal=goal,
            tips=tips
        )

    def generate_overall_goal(self, diagnoses: List, overall_score: float) -> str:
        """Generate overall training goal"""
        if overall_score < 40:
            return f"通过{len(diagnoses)}周的系统性训练，建立正确的羽毛球技术基础。"
        elif overall_score < 60:
            return f"通过针对性训练，纠正主要技术问题，整体技术评分提升至70分以上。"
        elif overall_score < 80:
            return f"通过精细化训练，优化技术细节，整体技术评分提升至85分以上。"
        else:
            return "通过高强度训练，进一步提高技术水平，向职业水平看齐。"

    def generate_training_tips(self, diagnoses: List) -> List[str]:
        """Generate general training tips"""
        tips = [
            "训练前务必做好热身，避免运动损伤",
            "动作质量比数量更重要，不要急于求成",
            "每2周进行一次技术检查，评估进步情况",
            "录制训练视频，对比分析改进效果",
            "保持充足的休息和营养补充"
        ]

        for diagnosis in diagnoses:
            if diagnosis.fix_difficulty == "hard":
                tips.append(f"对于{diagnosis.category}问题，需要更多耐心")

        return tips

    def generate_immediate_feedback(self, score: float, issues_count: int) -> Dict:
        """Generate immediate feedback for user"""
        if score >= 85:
            level = "优秀"
            message = "您的技术水平非常出色！继续保持。"
            color = "#4CAF50"
        elif score >= 70:
            level = "良好"
            message = "您有很好的技术基础，重点在于优化细节。"
            color = "#1890ff"
        elif score >= 50:
            level = "一般"
            message = "您的基本动作需要系统性改进。"
            color = "#FAAD14"
        else:
            level = "需改进"
            message = "建议从基础动作开始系统学习。"
            color = "#F44336"

        return {
            "score": score,
            "level": level,
            "message": message,
            "color": color,
            "issues_found": issues_count
        }
