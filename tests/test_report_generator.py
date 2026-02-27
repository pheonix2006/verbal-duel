"""
复盘报告生成器测试用例

测试 ReportGenerator 模块的所有组件：
- ReportTemplate: 报告模板数据类
- ConversationHighlighter: 对话高光提取器
- ImprovementMapper: 改进地图生成器
- GhostDialogGenerator: 幽灵对话生成器
- ReportGenerator: 主生成器
"""

import pytest
from datetime import datetime
from dataclasses import asdict
from unittest.mock import Mock, patch, MagicMock

from src.voice_chat.services.report_generator import (
    ReportTemplate,
    HighlightMoment,
    ImprovementArea,
    GhostDialog,
    ConversationHighlighter,
    ImprovementMapper,
    GhostDialogGenerator,
    ReportGenerator,
    get_report_generator,
    reset_report_generator,
)


class TestHighlightMoment:
    """测试高光时刻数据类"""

    def test_create_highlight_moment(self):
        """测试创建高光时刻"""
        moment = HighlightMoment(
            turn_index=3,
            user_text="I would really appreciate if you could help me with this.",
            reason="使用了非常地道的委婉表达",
            score=0.95,
            expressions_used=["I would really appreciate"],
        )

        assert moment.turn_index == 3
        assert moment.score == 0.95
        assert len(moment.expressions_used) == 1

    def test_highlight_moment_to_dict(self):
        """测试高光时刻转换为字典"""
        moment = HighlightMoment(
            turn_index=1,
            user_text="Hello",
            reason="Greeting",
            score=0.8,
            expressions_used=[],
        )

        result = moment.to_dict()
        assert result["turn_index"] == 1
        assert result["user_text"] == "Hello"
        assert result["score"] == 0.8


class TestImprovementArea:
    """测试改进区域数据类"""

    def test_create_improvement_area(self):
        """测试创建改进区域"""
        area = ImprovementArea(
            category="grammar",
            issue="时态使用错误",
            frequency=3,
            examples=["I going to", "She go there"],
            suggestion="注意动词时态的一致性",
            severity="medium",
        )

        assert area.category == "grammar"
        assert area.frequency == 3
        assert area.severity == "medium"

    def test_improvement_area_to_dict(self):
        """测试改进区域转换为字典"""
        area = ImprovementArea(
            category="fillers",
            issue="使用过多填充词",
            frequency=5,
            examples=["um", "uh", "like"],
            suggestion="尝试用短暂停顿代替填充词",
            severity="low",
        )

        result = area.to_dict()
        assert result["category"] == "fillers"
        assert result["frequency"] == 5


class TestGhostDialog:
    """测试幽灵对话数据类"""

    def test_create_ghost_dialog(self):
        """测试创建幽灵对话"""
        ghost = GhostDialog(
            turn_index=5,
            original_text="I want refund now!",
            improved_text="I would like to request a refund, please.",
            improvement_type="politeness",
            explanation="原句语气过于直接，改进版本使用了委婉表达",
        )

        assert ghost.turn_index == 5
        assert ghost.improvement_type == "politeness"
        assert "would like" in ghost.improved_text

    def test_ghost_dialog_to_dict(self):
        """测试幽灵对话转换为字典"""
        ghost = GhostDialog(
            turn_index=2,
            original_text="Give me that",
            improved_text="Could I have that, please?",
            improvement_type="politeness",
            explanation="Be more polite",
        )

        result = ghost.to_dict()
        assert result["turn_index"] == 2
        assert result["original_text"] == "Give me that"


class TestReportTemplate:
    """测试报告模板数据类"""

    def test_create_report_template(self):
        """测试创建报告模板"""
        report = ReportTemplate(
            conversation_id="conv-123",
            scenario_title="The Impossible Refund",
            created_at="2026-02-14T10:00:00",
            duration_seconds=300,
            total_turns=10,
            overall_score=0.78,
            xp_gained=150,
        )

        assert report.conversation_id == "conv-123"
        assert report.overall_score == 0.78
        assert len(report.highlights) == 0
        assert len(report.improvements) == 0
        assert len(report.ghost_dialogs) == 0

    def test_report_template_to_dict(self):
        """测试报告转换为字典"""
        report = ReportTemplate(
            conversation_id="conv-456",
            scenario_title="Test Scenario",
            created_at="2026-02-14T11:00:00",
            duration_seconds=180,
            total_turns=6,
            overall_score=0.85,
            xp_gained=200,
        )

        result = report.to_dict()

        assert result["conversation_id"] == "conv-456"
        assert result["scenario_title"] == "Test Scenario"
        assert "highlights" in result
        assert "improvements" in result
        assert "ghost_dialogs" in result


class TestConversationHighlighter:
    """测试对话高光提取器"""

    @pytest.fixture
    def highlighter(self):
        """创建高光提取器实例"""
        return ConversationHighlighter()

    @pytest.fixture
    def sample_conversation(self):
        """创建示例对话数据"""
        return [
            {
                "role": "user",
                "content": "Hello, I would like to return this product.",
                "analysis": {
                    "quality_metrics": {
                        "grammar_score": 0.9,
                        "politeness_level": "formal",
                    },
                    "feedback_hints": ["Good opening!"],
                },
            },
            {
                "role": "assistant",
                "content": "Certainly, sir. How can I help you?",
            },
            {
                "role": "user",
                "content": "I want money back!",
                "analysis": {
                    "quality_metrics": {
                        "grammar_score": 0.6,
                        "politeness_level": "casual",
                    },
                    "feedback_hints": ["Try to be more polite"],
                },
            },
            {
                "role": "assistant",
                "content": "I understand your frustration.",
            },
            {
                "role": "user",
                "content": "I would really appreciate if you could process the refund for me.",
                "analysis": {
                    "quality_metrics": {
                        "grammar_score": 0.95,
                        "politeness_level": "formal",
                        "native_expressions": ["I would really appreciate"],
                    },
                    "feedback_hints": ["Native-like expression!"],
                    "xp_gained": 30,
                },
            },
        ]

    def test_extract_highlights(self, highlighter, sample_conversation):
        """测试提取高光时刻"""
        highlights = highlighter.extract_highlights(sample_conversation)

        # 应该至少提取到一个高光
        assert len(highlights) >= 1

        # 第一个高光应该是得分最高的
        best_highlight = highlights[0]
        assert best_highlight.score >= 0.8

    def test_extract_highlights_empty_conversation(self, highlighter):
        """测试空对话的高光提取"""
        highlights = highlighter.extract_highlights([])
        assert highlights == []

    def test_calculate_turn_score(self, highlighter):
        """测试计算单轮得分"""
        analysis = {
            "quality_metrics": {
                "grammar_score": 0.9,
                "politeness_level": "formal",
            },
            "feedback_hints": ["Good!", "Excellent choice"],
            "xp_gained": 20,
        }

        score = highlighter._calculate_turn_score(analysis)
        assert 0.0 <= score <= 1.0
        assert score >= 0.7  # 高分情况

    def test_determine_highlight_reason(self, highlighter):
        """测试确定高光原因"""
        # 地道表达
        analysis1 = {
            "quality_metrics": {"native_expressions": ["I would appreciate"]}
        }
        reason1 = highlighter._determine_highlight_reason(analysis1)
        assert "地道" in reason1 or "native" in reason1.lower()

        # 语法完美
        analysis2 = {"quality_metrics": {"grammar_score": 0.98}}
        reason2 = highlighter._determine_highlight_reason(analysis2)
        assert "语法" in reason2 or "grammar" in reason2.lower()


class TestImprovementMapper:
    """测试改进地图生成器"""

    @pytest.fixture
    def mapper(self):
        """创建改进地图生成器实例"""
        return ImprovementMapper()

    @pytest.fixture
    def sample_analyses(self):
        """创建示例分析数据"""
        return [
            {
                "quality_metrics": {
                    "grammar_score": 0.6,
                    "audio": {"filler_probability": 0.3},
                },
                "objectives": {
                    "polite_persistence": {"achieved": False, "progress": 0.3}
                },
                "feedback_hints": ["Grammar issue detected"],
            },
            {
                "quality_metrics": {
                    "grammar_score": 0.7,
                    "audio": {"filler_probability": 0.4},
                },
                "objectives": {
                    "no_filler_words": {"achieved": False, "progress": 0.2}
                },
                "feedback_hints": ["Too many filler words"],
            },
        ]

    def test_generate_improvement_map(self, mapper, sample_analyses):
        """测试生成改进地图"""
        improvements = mapper.generate_improvement_map(sample_analyses)

        # 应该检测到语法问题
        grammar_issues = [i for i in improvements if i.category == "grammar"]
        assert len(grammar_issues) >= 1

        # 应该检测到填充词问题
        filler_issues = [i for i in improvements if i.category == "fillers"]
        assert len(filler_issues) >= 1

    def test_generate_improvement_map_empty(self, mapper):
        """测试空分析的改进地图"""
        improvements = mapper.generate_improvement_map([])
        assert improvements == []

    def test_categorize_issue(self, mapper):
        """测试问题分类"""
        # 语法问题
        analysis = {"quality_metrics": {"grammar_score": 0.5}}
        category = mapper._categorize_issue(analysis)
        assert category == "grammar"

        # 填充词问题
        analysis = {"quality_metrics": {"audio": {"filler_probability": 0.5}}}
        category = mapper._categorize_issue(analysis)
        assert category == "fillers"

    def test_calculate_severity(self, mapper):
        """测试严重程度计算"""
        # 高频问题
        severity = mapper._calculate_severity(frequency=5, score=0.4)
        assert severity == "high"

        # 中频问题
        severity = mapper._calculate_severity(frequency=3, score=0.6)
        assert severity == "medium"

        # 低频问题
        severity = mapper._calculate_severity(frequency=1, score=0.8)
        assert severity == "low"


class TestGhostDialogGenerator:
    """测试幽灵对话生成器"""

    @pytest.fixture
    def generator(self):
        """创建幽灵对话生成器实例"""
        return GhostDialogGenerator()

    @pytest.fixture
    def sample_weak_turns(self):
        """创建表现较弱的对话轮次"""
        return [
            {
                "turn_index": 2,
                "user_text": "I want refund!",
                "analysis": {
                    "quality_metrics": {
                        "grammar_score": 0.6,
                        "politeness_level": "casual",
                    },
                    "feedback_hints": ["Try to be more polite"],
                },
            },
            {
                "turn_index": 4,
                "user_text": "um, uh, give me that thing",
                "analysis": {
                    "quality_metrics": {
                        "grammar_score": 0.5,
                        "audio": {"filler_probability": 0.6},
                    },
                    "feedback_hints": ["Too many filler words"],
                },
            },
        ]

    def test_generate_ghost_dialogs(self, generator, sample_weak_turns):
        """测试生成幽灵对话"""
        ghost_dialogs = generator.generate_ghost_dialogs(sample_weak_turns)

        assert len(ghost_dialogs) >= 1
        assert all(g.original_text != g.improved_text for g in ghost_dialogs)

    def test_generate_ghost_dialogs_empty(self, generator):
        """测试空输入的幽灵对话生成"""
        ghost_dialogs = generator.generate_ghost_dialogs([])
        assert ghost_dialogs == []

    def test_improve_politeness(self, generator):
        """测试改进礼貌程度"""
        original = "Give me the refund now!"
        improved = generator._improve_politeness(original)

        assert "could" in improved.lower() or "would" in improved.lower() or "please" in improved.lower()
        assert improved != original

    def test_remove_fillers(self, generator):
        """测试移除填充词"""
        original = "um, uh, I want, like, a refund"
        improved = generator._remove_fillers(original)

        assert "um" not in improved.lower()
        assert "uh" not in improved.lower()
        assert "like" not in improved or "refund" in improved

    def test_determine_improvement_type(self, generator):
        """测试确定改进类型"""
        # 礼貌问题
        analysis = {"quality_metrics": {"politeness_level": "casual"}}
        imp_type = generator._determine_improvement_type(analysis)
        assert imp_type == "politeness"

        # 填充词问题
        analysis = {"quality_metrics": {"audio": {"filler_probability": 0.6}}}
        imp_type = generator._determine_improvement_type(analysis)
        assert imp_type == "fillers"


class TestReportGenerator:
    """测试主报告生成器"""

    @pytest.fixture
    def generator(self):
        """创建报告生成器实例"""
        return ReportGenerator()

    @pytest.fixture
    def sample_conversation_data(self):
        """创建完整的示例对话数据"""
        return {
            "conversation_id": "conv-test-123",
            "scenario_title": "The Impossible Refund",
            "created_at": "2026-02-14T10:00:00",
            "duration_seconds": 300,
            "messages": [
                {
                    "role": "user",
                    "content": "Hello, I would like to return this product.",
                    "analysis": {
                        "quality_metrics": {
                            "grammar_score": 0.9,
                            "politeness_level": "formal",
                        },
                        "feedback_hints": ["Good opening!"],
                        "xp_gained": 10,
                    },
                },
                {
                    "role": "assistant",
                    "content": "Certainly. What seems to be the problem?",
                },
                {
                    "role": "user",
                    "content": "I want money back!",
                    "analysis": {
                        "quality_metrics": {
                            "grammar_score": 0.6,
                            "politeness_level": "casual",
                        },
                        "feedback_hints": ["Try to be more polite"],
                        "xp_gained": 5,
                    },
                },
                {
                    "role": "assistant",
                    "content": "I understand your frustration.",
                },
                {
                    "role": "user",
                    "content": "I would really appreciate if you could process the refund.",
                    "analysis": {
                        "quality_metrics": {
                            "grammar_score": 0.95,
                            "politeness_level": "formal",
                            "native_expressions": ["would really appreciate"],
                        },
                        "feedback_hints": ["Native-like expression! +20 XP"],
                        "xp_gained": 30,
                    },
                },
            ],
            "analyses": [
                {
                    "quality_metrics": {
                        "grammar_score": 0.6,
                        "politeness_level": "casual",
                    },
                    "objectives": {"polite_persistence": {"achieved": False, "progress": 0.3}},
                    "feedback_hints": ["Grammar issue detected"],
                },
                {
                    "quality_metrics": {
                        "grammar_score": 0.95,
                        "politeness_level": "formal",
                        "native_expressions": ["would really appreciate"],
                    },
                    "objectives": {"polite_persistence": {"achieved": True, "progress": 1.0}},
                    "feedback_hints": ["Native-like expression!"],
                },
            ],
        }

    def test_generate_report(self, generator, sample_conversation_data):
        """测试生成完整报告"""
        report = generator.generate_report(sample_conversation_data)

        assert isinstance(report, ReportTemplate)
        assert report.conversation_id == "conv-test-123"
        assert report.scenario_title == "The Impossible Refund"
        assert report.overall_score >= 0.0
        assert report.xp_gained > 0

        # 应该有高光时刻
        assert len(report.highlights) >= 1

    def test_calculate_overall_score(self, generator, sample_conversation_data):
        """测试计算总体得分"""
        analyses = sample_conversation_data["analyses"]
        score = generator._calculate_overall_score(analyses)

        assert 0.0 <= score <= 1.0

    def test_calculate_total_xp(self, generator, sample_conversation_data):
        """测试计算总经验值"""
        messages = sample_conversation_data["messages"]
        xp = generator._calculate_total_xp(messages)

        assert xp == 45  # 10 + 5 + 30

    def test_count_user_turns(self, generator, sample_conversation_data):
        """测试计算用户对话轮次"""
        messages = sample_conversation_data["messages"]
        turns = generator._count_user_turns(messages)

        assert turns == 3  # 3 user messages

    def test_get_singleton(self):
        """测试单例模式"""
        reset_report_generator()

        gen1 = get_report_generator()
        gen2 = get_report_generator()

        assert gen1 is gen2

        reset_report_generator()


class TestReportGeneratorIntegration:
    """报告生成器集成测试"""

    @pytest.fixture
    def full_conversation_data(self):
        """创建完整的集成测试数据"""
        return {
            "conversation_id": "integration-test-001",
            "scenario_title": "Business Negotiation",
            "created_at": "2026-02-14T12:00:00",
            "duration_seconds": 600,
            "messages": [
                {
                    "role": "user",
                    "content": "Good morning. I'm here to discuss the contract.",
                    "analysis": {
                        "quality_metrics": {
                            "grammar_score": 0.85,
                            "politeness_level": "formal",
                        },
                        "xp_gained": 15,
                    },
                },
                {"role": "assistant", "content": "Good morning. Please have a seat."},
                {
                    "role": "user",
                    "content": "um, uh, I think the price is too high",
                    "analysis": {
                        "quality_metrics": {
                            "grammar_score": 0.55,
                            "politeness_level": "neutral",
                            "audio": {"filler_probability": 0.5},
                        },
                        "xp_gained": 5,
                    },
                },
                {
                    "role": "assistant",
                    "content": "I understand your concern about the pricing.",
                },
                {
                    "role": "user",
                    "content": "Could we perhaps find a middle ground that works for both parties?",
                    "analysis": {
                        "quality_metrics": {
                            "grammar_score": 0.95,
                            "politeness_level": "formal",
                            "native_expressions": ["find a middle ground"],
                        },
                        "xp_gained": 35,
                    },
                },
            ],
            "analyses": [
                {
                    "quality_metrics": {"grammar_score": 0.55},
                    "objectives": {"negotiation": {"achieved": False, "progress": 0.2}},
                },
                {
                    "quality_metrics": {"grammar_score": 0.95},
                    "objectives": {"negotiation": {"achieved": True, "progress": 1.0}},
                },
            ],
        }

    def test_full_report_generation(self, full_conversation_data):
        """测试完整报告生成流程"""
        generator = ReportGenerator()
        report = generator.generate_report(full_conversation_data)

        # 验证报告基本结构
        assert report.conversation_id == "integration-test-001"
        assert report.total_turns == 3

        # 验证高光时刻
        assert len(report.highlights) >= 1
        best_highlight = report.highlights[0]
        assert best_highlight.score >= 0.8

        # 验证改进区域
        assert len(report.improvements) >= 1

        # 验证幽灵对话
        assert len(report.ghost_dialogs) >= 1

        # 验证可以转换为字典
        report_dict = report.to_dict()
        assert "highlights" in report_dict
        assert "improvements" in report_dict
        assert "ghost_dialogs" in report_dict


class TestReportAPIEndpoints:
    """报告 API 端点测试"""

    @pytest.fixture
    def mock_database_session(self):
        """创建模拟数据库会话"""
        session = MagicMock()

        # 模拟会话对象
        conversation = MagicMock()
        conversation.id = "test-conv-123"
        conversation.title = "Test Scenario"
        conversation.created_at = datetime(2026, 2, 14, 10, 0, 0)

        # 模拟消息
        messages = []
        for i, (role, content) in enumerate([
            ("user", "Hello"),
            ("assistant", "Hi there"),
            ("user", "How are you?"),
        ]):
            msg = MagicMock()
            msg.id = f"msg-{i}"
            msg.role = role
            msg.content = content
            msg.audio_path = None
            msg.created_at = datetime(2026, 2, 14, 10, i, 0)
            msg.to_dict = lambda r=role, c=content: {
                "id": f"msg-{r}",
                "role": r,
                "content": c,
                "audio_path": None,
                "created_at": "2026-02-14T10:00:00",
            }
            messages.append(msg)

        return session, conversation, messages

    def test_report_generate_request_model(self):
        """测试报告生成请求模型"""
        from src.voice_chat.models import ReportGenerateRequest

        request = ReportGenerateRequest(
            conversation_id="conv-123",
            scenario_id="scenario-456",
            scenario_title="Test Scenario",
        )

        assert request.conversation_id == "conv-123"
        assert request.scenario_id == "scenario-456"
        assert request.scenario_title == "Test Scenario"

    def test_report_response_model(self):
        """测试报告响应模型"""
        from src.voice_chat.models import ReportResponse

        response = ReportResponse(
            conversation_id="conv-123",
            scenario_title="Test",
            created_at="2026-02-14T10:00:00",
            duration_seconds=300,
            total_turns=5,
            overall_score=0.85,
            xp_gained=100,
            highlights=[{"turn_index": 1, "user_text": "Good", "reason": "Great", "score": 0.9, "expressions_used": []}],
            improvements=[],
            ghost_dialogs=[],
            score_breakdown={"grammar": 0.8},
        )

        assert response.conversation_id == "conv-123"
        assert response.overall_score == 0.85
        assert len(response.highlights) == 1

    def test_report_generate_request_minimal(self):
        """测试最小报告生成请求"""
        from src.voice_chat.models import ReportGenerateRequest

        request = ReportGenerateRequest(conversation_id="conv-123")

        assert request.conversation_id == "conv-123"
        assert request.scenario_id is None
        assert request.scenario_title is None
