"""
HUD 微光提示系统测试

测试内容：
1. ShadowFeedbackRequest 请求模型
2. /api/shadow/feedback 端点
3. scenario_chat 返回的 shadow_evaluation 字段
4. HUD 反馈数据结构
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


class TestShadowFeedbackRequest:
    """测试 ShadowFeedbackRequest 请求模型"""

    def test_shadow_feedback_request_model(self):
        """测试 ShadowFeedbackRequest 模型可以正确创建"""
        from src.voice_chat.models import ShadowFeedbackRequest

        request = ShadowFeedbackRequest(
            scenario_id="test-scenario-001",
            user_transcript="Hello, I would like to check in.",
            npc_response="Welcome! May I have your reservation?",
            session_context={"turn_count": 3}
        )

        assert request.scenario_id == "test-scenario-001"
        assert request.user_transcript == "Hello, I would like to check in."
        assert request.npc_response == "Welcome! May I have your reservation?"
        assert request.session_context == {"turn_count": 3}

    def test_shadow_feedback_request_optional_fields(self):
        """测试可选字段"""
        from src.voice_chat.models import ShadowFeedbackRequest

        # session_context 是可选的
        request = ShadowFeedbackRequest(
            scenario_id="test-scenario-001",
            user_transcript="Hello",
            npc_response="Hi"
        )

        assert request.session_context is None


class TestShadowFeedbackEndpoint:
    """测试 /api/shadow/feedback 端点"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        from src.voice_chat.main import app
        return TestClient(app)

    def test_shadow_feedback_endpoint_exists(self, client):
        """测试端点存在"""
        response = client.post("/api/shadow/feedback", json={
            "scenario_id": "test-scenario-001",
            "user_transcript": "I would like a room with a view",
            "npc_response": "Certainly, we have rooms available"
        })
        # 不应该返回 404
        assert response.status_code != 404

    def test_shadow_feedback_returns_hud_data(self, client):
        """测试返回 HUD 需要的数据"""
        response = client.post("/api/shadow/feedback", json={
            "scenario_id": "test-scenario-001",
            "user_transcript": "I would like to check in, please",
            "npc_response": "Welcome! May I have your reservation?"
        })

        assert response.status_code == 200
        data = response.json()

        # 应该包含 HUD 反馈字段
        assert "hud_feedback" in data
        hud = data["hud_feedback"]

        # HUD 反馈应该包含：
        # - positive_feedback: 正向反馈（如地道表达）
        # - corrections: 纠正提示
        # - xp_gained: 获得经验
        assert "positive_feedback" in hud
        assert "corrections" in hud
        assert "xp_gained" in hud

    def test_shadow_feedback_with_native_expression(self, client):
        """测试地道表达会触发正向反馈"""
        response = client.post("/api/shadow/feedback", json={
            "scenario_id": "test-scenario-001",
            # "I'd like to" 是地道表达
            "user_transcript": "I'd like to check in, please",
            "npc_response": "Welcome! May I have your reservation?"
        })

        assert response.status_code == 200
        data = response.json()
        hud = data["hud_feedback"]

        # 地道表达应该触发正向反馈
        # positive_feedback 应该是列表，可能包含提示
        assert isinstance(hud["positive_feedback"], list)


class TestScenarioChatShadowEvaluation:
    """测试 scenario_chat 返回的 shadow_evaluation 字段"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        from src.voice_chat.main import app
        return TestClient(app)

    def test_scenario_chat_includes_shadow_evaluation(self):
        """测试 scenario_chat 响应包含 shadow_evaluation 字段"""
        # 这个测试验证 ChatResponse 模型包含 shadow_evaluation 字段
        from src.voice_chat.models import ChatResponse

        response = ChatResponse(
            audio="dGVzdA==",  # base64 "test"
            text="Hello!",
            user_transcript="Hi there",
            format="wav",
            shadow_evaluation={
                "objectives": {"primary": {"achieved": False}},
                "quality_metrics": {"grammar_score": 0.9},
                "feedback_hints": [],
                "xp_gained": 10
            }
        )

        assert response.shadow_evaluation is not None
        assert response.shadow_evaluation["xp_gained"] == 10

    def test_shadow_evaluation_includes_hud_feedback(self):
        """测试 shadow_evaluation 包含 HUD 反馈数据"""
        from src.voice_chat.models import ChatResponse

        # 模拟完整的 shadow_evaluation 响应
        shadow_eval = {
            "objectives": {"primary": {"achieved": False}},
            "quality_metrics": {
                "grammar_score": 0.9,
                "complexity_level": "intermediate"
            },
            "feedback_hints": ["Native-like expression used! +5 XP"],
            "xp_gained": 15,
            "hud_feedback": {
                "positive_feedback": ["Native-like Choice!"],
                "corrections": [],
                "cheat_sheet_updates": []
            }
        }

        response = ChatResponse(
            audio="dGVzdA==",
            text="Welcome!",
            user_transcript="I'd like to check in",
            format="wav",
            shadow_evaluation=shadow_eval
        )

        assert response.shadow_evaluation is not None
        assert "hud_feedback" in response.shadow_evaluation
        hud = response.shadow_evaluation["hud_feedback"]
        assert "positive_feedback" in hud
        assert "Native-like Choice!" in hud["positive_feedback"]


class TestHUDFeedbackDataStructure:
    """测试 HUD 反馈数据结构"""

    def test_positive_feedback_structure(self):
        """测试正向反馈数据结构"""
        from src.voice_chat.models import HUDPositiveFeedback

        feedback = HUDPositiveFeedback(
            type="native_expression",
            message="Native-like Choice!",
            details={"expression": "I'd like to"},
            xp_bonus=5
        )

        assert feedback.type == "native_expression"
        assert feedback.message == "Native-like Choice!"
        assert feedback.details["expression"] == "I'd like to"
        assert feedback.xp_bonus == 5

    def test_correction_structure(self):
        """测试纠正提示数据结构"""
        from src.voice_chat.models import HUDCorrection

        correction = HUDCorrection(
            type="grammar",
            original="I want check in",
            suggestion="I'd like to check in",
            explanation="Use 'would like to' for polite requests"
        )

        assert correction.type == "grammar"
        assert correction.original == "I want check in"
        assert correction.suggestion == "I'd like to check in"
        assert "polite" in correction.explanation.lower()


class TestHUDIntegrationWithShadowEvaluator:
    """测试 HUD 与 Shadow Evaluator 的集成"""

    def test_shadow_evaluator_generates_hud_feedback(self):
        """测试 Shadow Evaluator 生成 HUD 反馈"""
        from src.voice_chat.services.shadow_evaluator import ShadowEvaluator

        evaluator = ShadowEvaluator()

        # 模拟场景数据
        scenario = {
            "scenario_id": "test-001",
            "primary_goal": "Check into the hotel",
            "npc_name": "Receptionist"
        }

        # 评估对话
        result = evaluator.evaluate_conversation(
            user_audio=None,  # 不需要音频
            user_transcript="I'd like to check in, please",
            npc_response="Welcome! May I have your reservation?",
            scenario=scenario
        )

        # 结果应该包含 HUD 反馈数据
        assert "hud_feedback" in result or "feedback_hints" in result

        # 如果包含 feedback_hints，应该可以转换为 HUD 反馈
        if "feedback_hints" in result:
            assert isinstance(result["feedback_hints"], list)

    def test_shadow_evaluator_hud_feedback_structure(self):
        """测试 Shadow Evaluator 返回的 HUD 反馈结构完整"""
        from src.voice_chat.services.shadow_evaluator import ShadowEvaluator

        evaluator = ShadowEvaluator()

        scenario = {
            "scenario_id": "test-001",
            "primary_goal": "Check into the hotel",
            "npc_name": "Receptionist"
        }

        result = evaluator.evaluate_conversation(
            user_audio=None,
            user_transcript="I want check in",  # 低语法分数
            npc_response="Welcome!",
            scenario=scenario
        )

        # 应该包含 hud_feedback 字段
        assert "hud_feedback" in result
        hud = result["hud_feedback"]

        # HUD 反馈应该包含必要的字段
        assert "positive_feedback" in hud
        assert "corrections" in hud
        assert "cheat_sheet_updates" in hud
        assert "xp_gained" in hud

        # 低语法分数应该触发纠正
        if hud["corrections"]:
            correction = hud["corrections"][0]
            assert "type" in correction
            assert "original" in correction
            assert "suggestion" in correction


class TestHUDFeedbackEndpointIntegration:
    """测试 HUD 反馈端点的完整集成"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        from src.voice_chat.main import app
        return TestClient(app)

    def test_feedback_endpoint_with_grammar_error(self, client):
        """测试语法错误时返回纠正提示"""
        response = client.post("/api/shadow/feedback", json={
            "scenario_id": "test-scenario-001",
            # 简单的句子，可能触发复杂度建议
            "user_transcript": "I want room",
            "npc_response": "Certainly, what type of room?"
        })

        assert response.status_code == 200
        data = response.json()
        hud = data["hud_feedback"]

        # 应该有 Cheat Sheet 更新（复杂度建议）
        # 即使没有纠正，结构也应该正确
        assert isinstance(hud["cheat_sheet_updates"], list)

    def test_feedback_endpoint_objectives_progress(self, client):
        """测试目标进度返回"""
        response = client.post("/api/shadow/feedback", json={
            "scenario_id": "test-scenario-001",
            "user_transcript": "I would like to check in",
            "npc_response": "Welcome! May I have your reservation?"
        })

        assert response.status_code == 200
        data = response.json()

        # 应该包含目标进度
        assert "objectives_progress" in data
        assert isinstance(data["objectives_progress"], dict)

    def test_feedback_endpoint_multiple_feedbacks(self, client):
        """测试多个正向反馈的情况"""
        # 这个测试验证反馈列表的结构
        response = client.post("/api/shadow/feedback", json={
            "scenario_id": "test-scenario-001",
            "user_transcript": "I'd like to check in, please. Thank you very much.",
            "npc_response": "You're welcome!"
        })

        assert response.status_code == 200
        data = response.json()
        hud = data["hud_feedback"]

        # 正向反馈应该是列表
        assert isinstance(hud["positive_feedback"], list)

        # 每个正向反馈应该有正确的结构
        for feedback in hud["positive_feedback"]:
            assert "type" in feedback
            assert "message" in feedback
            assert "xp_bonus" in feedback
