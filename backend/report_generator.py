"""
复盘报告生成器模块

实现对话结束后的复盘报告生成，包含：
- ReportTemplate: 报告模板数据类
- HighlightMoment: 高光时刻数据类
- ImprovementArea: 改进区域数据类
- GhostDialog: 幽灵对话数据类
- ConversationHighlighter: 对话高光提取器
- ImprovementMapper: 改进地图生成器
- GhostDialogGenerator: 幽灵对话生成器
- ReportGenerator: 主生成器
"""

import logging
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class HighlightMoment:
    """高光时刻数据类 - 展示用户表现最好的对话片段"""

    turn_index: int  # 对话轮次索引
    user_text: str  # 用户说的内容
    reason: str  # 为什么这是高光
    score: float  # 得分 (0.0 - 1.0)
    expressions_used: List[str] = field(default_factory=list)  # 使用的地道表达

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)


@dataclass
class ImprovementArea:
    """改进区域数据类 - 基于 Shadow Evaluator 分析的问题"""

    category: str  # 问题类别: grammar, fillers, politeness, vocabulary
    issue: str  # 具体问题描述
    frequency: int  # 出现频率
    examples: List[str]  # 示例
    suggestion: str  # 改进建议
    severity: str  # 严重程度: low, medium, high

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)


@dataclass
class GhostDialog:
    """幽灵对话数据类 - 平行时空里的完美对话"""

    turn_index: int  # 原始对话轮次索引
    original_text: str  # 用户原始说的内容
    improved_text: str  # 改进后的版本
    improvement_type: str  # 改进类型: politeness, grammar, fillers, vocabulary
    explanation: str  # 解释为什么这样改进

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)


@dataclass
class ReportTemplate:
    """报告模板数据类 - 完整的复盘报告"""

    conversation_id: str
    scenario_title: str
    created_at: str
    duration_seconds: int
    total_turns: int
    overall_score: float  # 总体得分 (0.0 - 1.0)
    xp_gained: int  # 获得的总经验值

    # 可选字段
    primary_goal_achieved: bool = False
    secondary_goals_progress: Dict[str, float] = field(default_factory=dict)

    # 报告内容
    highlights: List[HighlightMoment] = field(default_factory=list)
    improvements: List[ImprovementArea] = field(default_factory=list)
    ghost_dialogs: List[GhostDialog] = field(default_factory=list)

    # 评分明细
    score_breakdown: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "conversation_id": self.conversation_id,
            "scenario_title": self.scenario_title,
            "created_at": self.created_at,
            "duration_seconds": self.duration_seconds,
            "total_turns": self.total_turns,
            "overall_score": self.overall_score,
            "xp_gained": self.xp_gained,
            "primary_goal_achieved": self.primary_goal_achieved,
            "secondary_goals_progress": self.secondary_goals_progress,
            "highlights": [h.to_dict() for h in self.highlights],
            "improvements": [i.to_dict() for i in self.improvements],
            "ghost_dialogs": [g.to_dict() for g in self.ghost_dialogs],
            "score_breakdown": self.score_breakdown,
        }


class ConversationHighlighter:
    """对话高光提取器 - 分析对话历史，识别表现最好的片段"""

    # 高光判定阈值
    HIGHLIGHT_THRESHOLD = 0.75
    MAX_HIGHLIGHTS = 5

    def extract_highlights(
        self, conversation: List[Dict[str, Any]]
    ) -> List[HighlightMoment]:
        """提取对话中的高光时刻

        Args:
            conversation: 对话消息列表，每个消息包含 role, content, analysis

        Returns:
            高光时刻列表，按得分降序排列
        """
        highlights = []

        for turn_index, message in enumerate(conversation):
            # 只分析用户消息
            if message.get("role") != "user":
                continue

            analysis = message.get("analysis", {})
            if not analysis:
                continue

            # 计算该轮得分
            score = self._calculate_turn_score(analysis)

            # 超过阈值才作为高光
            if score >= self.HIGHLIGHT_THRESHOLD:
                user_text = message.get("content", "")
                reason = self._determine_highlight_reason(analysis)
                expressions = self._extract_expressions(analysis)

                highlight = HighlightMoment(
                    turn_index=turn_index,
                    user_text=user_text,
                    reason=reason,
                    score=score,
                    expressions_used=expressions,
                )
                highlights.append(highlight)

        # 按得分排序，取前 MAX_HIGHLIGHTS 个
        highlights.sort(key=lambda h: h.score, reverse=True)
        return highlights[: self.MAX_HIGHLIGHTS]

    def _calculate_turn_score(self, analysis: Dict[str, Any]) -> float:
        """计算单轮对话得分"""
        metrics = analysis.get("quality_metrics", {})
        score = 0.0
        count = 0

        # 语法分数
        if "grammar_score" in metrics:
            score += metrics["grammar_score"]
            count += 1

        # 礼貌程度转换为分数
        politeness = metrics.get("politeness_level", "neutral")
        politeness_score = {"formal": 0.9, "neutral": 0.7, "casual": 0.5}.get(
            politeness, 0.7
        )
        score += politeness_score
        count += 1

        # 地道表达加分
        if metrics.get("native_expressions"):
            score += min(1.0, 0.8 + len(metrics["native_expressions"]) * 0.1)
            count += 1

        # XP 奖励加分
        xp = analysis.get("xp_gained", 0)
        if xp > 20:
            score += 0.9
            count += 1

        return score / count if count > 0 else 0.5

    def _determine_highlight_reason(self, analysis: Dict[str, Any]) -> str:
        """确定高光原因"""
        metrics = analysis.get("quality_metrics", {})

        # 检查地道表达
        if metrics.get("native_expressions"):
            expressions = metrics["native_expressions"]
            return f"使用了地道的表达: {', '.join(expressions[:2])}"

        # 检查语法
        grammar = metrics.get("grammar_score", 0)
        if grammar >= 0.9:
            return "语法完美，表达流畅"

        # 检查礼貌程度
        politeness = metrics.get("politeness_level", "")
        if politeness == "formal":
            return "使用了恰当的礼貌用语"

        # 检查 XP 奖励
        xp = analysis.get("xp_gained", 0)
        if xp > 20:
            return "出色的表达获得了额外奖励"

        return "整体表现优秀"

    def _extract_expressions(self, analysis: Dict[str, Any]) -> List[str]:
        """提取使用的地道表达"""
        metrics = analysis.get("quality_metrics", {})
        return metrics.get("native_expressions", [])


class ImprovementMapper:
    """改进地图生成器 - 基于 Shadow Evaluator 分析生成问题分布"""

    # 问题检测阈值
    GRAMMAR_THRESHOLD = 0.7
    FILLER_THRESHOLD = 0.3

    def generate_improvement_map(
        self, analyses: List[Dict[str, Any]]
    ) -> List[ImprovementArea]:
        """生成改进地图

        Args:
            analyses: Shadow Evaluator 分析结果列表

        Returns:
            改进区域列表
        """
        improvements = []

        # 按类别收集问题
        grammar_issues = []
        filler_issues = []
        politeness_issues = []
        vocabulary_issues = []

        for analysis in analyses:
            metrics = analysis.get("quality_metrics", {})

            # 检查语法问题
            grammar_score = metrics.get("grammar_score", 1.0)
            if grammar_score < self.GRAMMAR_THRESHOLD:
                grammar_issues.append(analysis)

            # 检查填充词问题
            audio = metrics.get("audio", {})
            filler_prob = audio.get("filler_probability", 0)
            if filler_prob > self.FILLER_THRESHOLD:
                filler_issues.append(analysis)

            # 检查礼貌问题
            politeness = metrics.get("politeness_level", "neutral")
            if politeness == "casual":
                politeness_issues.append(analysis)

        # 生成改进区域
        if grammar_issues:
            improvements.append(self._create_grammar_improvement(grammar_issues))

        if filler_issues:
            improvements.append(self._create_filler_improvement(filler_issues))

        if politeness_issues:
            improvements.append(self._create_politeness_improvement(politeness_issues))

        return improvements

    def _categorize_issue(self, analysis: Dict[str, Any]) -> str:
        """分类问题类型"""
        metrics = analysis.get("quality_metrics", {})

        grammar = metrics.get("grammar_score", 1.0)
        if grammar < self.GRAMMAR_THRESHOLD:
            return "grammar"

        audio = metrics.get("audio", {})
        if audio.get("filler_probability", 0) > self.FILLER_THRESHOLD:
            return "fillers"

        if metrics.get("politeness_level") == "casual":
            return "politeness"

        return "vocabulary"

    def _calculate_severity(self, frequency: int, score: float) -> str:
        """计算严重程度"""
        if frequency >= 4 or score < 0.5:
            return "high"
        elif frequency >= 2 or score < 0.7:
            return "medium"
        return "low"

    def _create_grammar_improvement(
        self, issues: List[Dict[str, Any]]
    ) -> ImprovementArea:
        """创建语法改进区域"""
        # 提取示例
        examples = []
        for issue in issues:
            hints = issue.get("feedback_hints", [])
            examples.extend([h for h in hints if "grammar" in h.lower() or "语法" in h])

        avg_score = sum(
            i.get("quality_metrics", {}).get("grammar_score", 0) for i in issues
        ) / len(issues)

        severity = self._calculate_severity(len(issues), avg_score)

        return ImprovementArea(
            category="grammar",
            issue="语法准确性需要提升",
            frequency=len(issues),
            examples=examples[:3] if examples else ["多注意动词时态和主谓一致"],
            suggestion="建议复习基础语法规则，特别是时态和句子结构",
            severity=severity,
        )

    def _create_filler_improvement(
        self, issues: List[Dict[str, Any]]
    ) -> ImprovementArea:
        """创建填充词改进区域"""
        examples = ["um", "uh", "like", "you know"]

        avg_filler = sum(
            i.get("quality_metrics", {}).get("audio", {}).get("filler_probability", 0)
            for i in issues
        ) / len(issues)

        severity = self._calculate_severity(len(issues), 1 - avg_filler)

        return ImprovementArea(
            category="fillers",
            issue="使用过多填充词",
            frequency=len(issues),
            examples=examples,
            suggestion="尝试用短暂的停顿代替填充词，这样听起来更自信",
            severity=severity,
        )

    def _create_politeness_improvement(
        self, issues: List[Dict[str, Any]]
    ) -> ImprovementArea:
        """创建礼貌改进区域"""
        return ImprovementArea(
            category="politeness",
            issue="语气过于随意",
            frequency=len(issues),
            examples=["Give me...", "I want...", "You should..."],
            suggestion="尝试使用更委婉的表达，如 'Could I have...', 'I would like...', 'Would it be possible...'",
            severity="medium",
        )


class GhostDialogGenerator:
    """幽灵对话生成器 - 生成平行时空里的完美对话"""

    # 触发幽灵对话的阈值
    WEAK_THRESHOLD = 0.7

    def generate_ghost_dialogs(
        self, weak_turns: List[Dict[str, Any]]
    ) -> List[GhostDialog]:
        """生成幽灵对话

        Args:
            weak_turns: 表现较弱的对话轮次

        Returns:
            幽灵对话列表
        """
        ghost_dialogs = []

        for turn in weak_turns:
            original_text = turn.get("user_text", "")
            analysis = turn.get("analysis", {})
            turn_index = turn.get("turn_index", 0)

            # 确定改进类型
            improvement_type = self._determine_improvement_type(analysis)

            # 生成改进版本
            improved_text = self._improve_text(original_text, improvement_type)

            # 生成解释
            explanation = self._generate_explanation(
                original_text, improved_text, improvement_type
            )

            ghost = GhostDialog(
                turn_index=turn_index,
                original_text=original_text,
                improved_text=improved_text,
                improvement_type=improvement_type,
                explanation=explanation,
            )
            ghost_dialogs.append(ghost)

        return ghost_dialogs

    def _determine_improvement_type(self, analysis: Dict[str, Any]) -> str:
        """确定改进类型"""
        metrics = analysis.get("quality_metrics", {})

        # 检查礼貌程度
        politeness = metrics.get("politeness_level", "neutral")
        if politeness == "casual":
            return "politeness"

        # 检查填充词
        audio = metrics.get("audio", {})
        if audio.get("filler_probability", 0) > 0.3:
            return "fillers"

        # 检查语法
        grammar = metrics.get("grammar_score", 1.0)
        if grammar < 0.7:
            return "grammar"

        return "vocabulary"

    def _improve_text(self, original: str, improvement_type: str) -> str:
        """改进文本"""
        if improvement_type == "politeness":
            return self._improve_politeness(original)
        elif improvement_type == "fillers":
            return self._remove_fillers(original)
        elif improvement_type == "grammar":
            return self._fix_grammar(original)
        else:
            return self._enhance_vocabulary(original)

    def _improve_politeness(self, text: str) -> str:
        """改进礼貌程度"""
        # 常见的直接表达 -> 委婉表达映射
        improvements = [
            ("I want", "I would like"),
            ("Give me", "Could I have"),
            ("You must", "Would it be possible to"),
            ("Do this", "Could you please"),
            ("I need", "I would appreciate if you could"),
            ("refund now", "a refund at your earliest convenience"),
        ]

        improved = text
        for direct, polite in improvements:
            if direct.lower() in improved.lower():
                # 保持大小写
                improved = improved.replace(direct, polite)
                improved = improved.replace(direct.lower(), polite.lower())
                improved = improved.replace(direct.upper(), polite.upper())

        # 如果句子以感叹号结尾且看起来像要求，改为问号
        if improved.endswith("!") and any(
            word in improved.lower() for word in ["give", "want", "need", "refund"]
        ):
            improved = improved[:-1] + "?"

        return improved

    def _remove_fillers(self, text: str) -> str:
        """移除填充词"""
        fillers = ["um", "uh", "er", "like", "you know", "I mean", "basically"]

        improved = text
        for filler in fillers:
            # 移除独立出现的填充词（各种边界情况）
            # 开头 + 逗号/空格
            improved = improved.replace(f"{filler},", "")
            improved = improved.replace(f"{filler} ", "")
            # 中间
            improved = improved.replace(f" {filler} ", " ")
            improved = improved.replace(f" {filler},", ",")
            # 结尾
            improved = improved.replace(f" {filler}", "")
            # 大小写变体
            improved = improved.replace(f"{filler.capitalize()} ", "")
            improved = improved.replace(f" {filler.capitalize()}", "")

        # 清理多余空格和逗号
        while "  " in improved:
            improved = improved.replace("  ", " ")
        while ",," in improved:
            improved = improved.replace(",,", ",")

        return improved.strip()

    def _fix_grammar(self, text: str) -> str:
        """修复语法问题"""
        # 常见语法错误 -> 正确形式
        fixes = [
            ("I going to", "I am going to"),
            ("She go", "She goes"),
            ("He don't", "He doesn't"),
            ("They was", "They were"),
            ("I was go", "I went"),
            ("more better", "better"),
            ("most fastest", "fastest"),
        ]

        improved = text
        for wrong, correct in fixes:
            if wrong.lower() in improved.lower():
                improved = improved.replace(wrong, correct)
                improved = improved.replace(wrong.lower(), correct.lower())

        return improved

    def _enhance_vocabulary(self, text: str) -> str:
        """增强词汇"""
        # 简单词汇 -> 更高级的词汇
        enhancements = [
            ("good", "excellent"),
            ("bad", "suboptimal"),
            ("big", "substantial"),
            ("small", "minor"),
            ("very", "extremely"),
        ]

        enhanced = text
        for simple, advanced in enhancements:
            # 只替换单独出现的词（避免替换部分匹配）
            enhanced = enhanced.replace(f" {simple} ", f" {advanced} ")
            enhanced = enhanced.replace(f" {simple}.", f" {advanced}.")
            enhanced = enhanced.replace(f" {simple},", f" {advanced},")

        return enhanced

    def _generate_explanation(
        self, original: str, improved: str, improvement_type: str
    ) -> str:
        """生成改进解释"""
        explanations = {
            "politeness": "原句语气过于直接。改进版本使用了委婉表达（如 'would like', 'could'），更符合正式场合的交流规范。",
            "fillers": "原句包含过多填充词（um, uh, like），影响表达的流畅性和专业性。改进版本移除了这些填充词。",
            "grammar": "原句存在语法问题。改进版本修正了时态或主谓一致等语法错误。",
            "vocabulary": "原句使用了较为简单的词汇。改进版本替换为更精准、更正式的表达。",
        }

        return explanations.get(
            improvement_type, "改进版本提供了更地道、更专业的表达方式。"
        )


class ReportGenerator:
    """主报告生成器 - 整合所有组件生成完整报告"""

    def __init__(self):
        """初始化生成器"""
        self.highlighter = ConversationHighlighter()
        self.improvement_mapper = ImprovementMapper()
        self.ghost_generator = GhostDialogGenerator()

    def generate_report(self, conversation_data: Dict[str, Any]) -> ReportTemplate:
        """生成完整报告

        Args:
            conversation_data: 包含对话数据的字典
                - conversation_id: 会话 ID
                - scenario_title: 场景标题
                - created_at: 创建时间
                - duration_seconds: 持续时间（秒）
                - messages: 消息列表
                - analyses: Shadow Evaluator 分析结果列表

        Returns:
            完整的报告模板
        """
        # 提取基本信息
        conversation_id = conversation_data.get("conversation_id", "")
        scenario_title = conversation_data.get("scenario_title", "Unknown Scenario")
        created_at = conversation_data.get("created_at", datetime.now().isoformat())
        duration_seconds = conversation_data.get("duration_seconds", 0)
        messages = conversation_data.get("messages", [])
        analyses = conversation_data.get("analyses", [])

        # 计算基本统计
        total_turns = self._count_user_turns(messages)
        xp_gained = self._calculate_total_xp(messages)
        overall_score = self._calculate_overall_score(analyses)

        # 创建报告模板
        report = ReportTemplate(
            conversation_id=conversation_id,
            scenario_title=scenario_title,
            created_at=created_at,
            duration_seconds=duration_seconds,
            total_turns=total_turns,
            overall_score=overall_score,
            xp_gained=xp_gained,
        )

        # 提取高光时刻
        report.highlights = self.highlighter.extract_highlights(messages)

        # 生成改进地图
        report.improvements = self.improvement_mapper.generate_improvement_map(analyses)

        # 生成幽灵对话
        weak_turns = self._identify_weak_turns(messages)
        report.ghost_dialogs = self.ghost_generator.generate_ghost_dialogs(weak_turns)

        # 计算评分明细
        report.score_breakdown = self._calculate_score_breakdown(analyses)

        # 检查目标完成情况
        report.primary_goal_achieved = self._check_primary_goal(analyses)
        report.secondary_goals_progress = self._get_secondary_goals_progress(analyses)

        return report

    def _count_user_turns(self, messages: List[Dict[str, Any]]) -> int:
        """计算用户对话轮次"""
        return sum(1 for m in messages if m.get("role") == "user")

    def _calculate_total_xp(self, messages: List[Dict[str, Any]]) -> int:
        """计算总经验值"""
        total = 0
        for message in messages:
            if message.get("role") == "user":
                analysis = message.get("analysis", {})
                total += analysis.get("xp_gained", 0)
        return total

    def _calculate_overall_score(self, analyses: List[Dict[str, Any]]) -> float:
        """计算总体得分"""
        if not analyses:
            return 0.0

        scores = []
        for analysis in analyses:
            metrics = analysis.get("quality_metrics", {})
            grammar = metrics.get("grammar_score", 0.5)
            scores.append(grammar)

        return sum(scores) / len(scores) if scores else 0.5

    def _identify_weak_turns(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """识别表现较弱的对话轮次"""
        weak_turns = []

        for turn_index, message in enumerate(messages):
            if message.get("role") != "user":
                continue

            analysis = message.get("analysis", {})
            if not analysis:
                continue

            metrics = analysis.get("quality_metrics", {})
            grammar = metrics.get("grammar_score", 1.0)
            politeness = metrics.get("politeness_level", "neutral")
            audio = metrics.get("audio", {})
            filler_prob = audio.get("filler_probability", 0)

            # 判断是否为弱表现
            is_weak = (
                grammar < 0.7
                or politeness == "casual"
                or filler_prob > 0.3
            )

            if is_weak:
                weak_turns.append({
                    "turn_index": turn_index,
                    "user_text": message.get("content", ""),
                    "analysis": analysis,
                })

        return weak_turns

    def _calculate_score_breakdown(
        self, analyses: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """计算评分明细"""
        if not analyses:
            return {}

        breakdown = {
            "grammar": 0.0,
            "politeness": 0.0,
            "fluency": 0.0,
        }

        count = len(analyses)

        for analysis in analyses:
            metrics = analysis.get("quality_metrics", {})

            # 语法分数
            breakdown["grammar"] += metrics.get("grammar_score", 0.5)

            # 礼貌分数
            politeness = metrics.get("politeness_level", "neutral")
            politeness_score = {"formal": 1.0, "neutral": 0.7, "casual": 0.4}.get(
                politeness, 0.7
            )
            breakdown["politeness"] += politeness_score

            # 流利度分数（基于填充词）
            audio = metrics.get("audio", {})
            filler_prob = audio.get("filler_probability", 0.1)
            breakdown["fluency"] += 1.0 - min(filler_prob, 1.0)

        # 计算平均值
        for key in breakdown:
            breakdown[key] = round(breakdown[key] / count, 2) if count > 0 else 0.0

        return breakdown

    def _check_primary_goal(self, analyses: List[Dict[str, Any]]) -> bool:
        """检查主要目标是否达成"""
        for analysis in analyses:
            objectives = analysis.get("objectives", {})
            primary = objectives.get("primary", {})
            if primary.get("achieved", False):
                return True
        return False

    def _get_secondary_goals_progress(
        self, analyses: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """获取次要目标进度"""
        progress = {}

        for analysis in analyses:
            objectives = analysis.get("objectives", {})
            for goal_id, goal_data in objectives.items():
                if goal_id == "primary":
                    continue
                if goal_id not in progress:
                    progress[goal_id] = goal_data.get("progress", 0.0)
                else:
                    progress[goal_id] = max(
                        progress[goal_id], goal_data.get("progress", 0.0)
                    )

        return progress


# 单例模式
_report_generator: Optional[ReportGenerator] = None


def get_report_generator() -> ReportGenerator:
    """获取报告生成器单例"""
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator()
    return _report_generator


def reset_report_generator() -> None:
    """重置报告生成器单例（用于测试）"""
    global _report_generator
    _report_generator = None
