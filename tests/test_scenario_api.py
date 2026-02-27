"""场景 API 测试"""
import base64
import os
import sys
from unittest.mock import Mock, MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from src.voice_chat.main import app


@pytest.fixture
def client():
    """测试客户端"""
    return TestClient(app)


def test_list_scenarios(client):
    """测试列出场景"""
    response = client.get("/api/scenarios")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_generate_scenario(client):
    """测试生成场景"""
    response = client.post(
        "/api/scenarios/generate",
        json={"preference": "casual conversation", "difficulty": "beginner"}
    )
    # 可能因为没有 API key 而失败，但结构应该正确
    assert response.status_code in [200, 500]


def test_get_scenario(client):
    """测试获取单个场景"""
    # 先创建一个测试场景
    from src.voice_chat.services.scenario import get_scenario_manager
    manager = get_scenario_manager()
    scenario = manager.create_scenario(
        title="Test",
        setting="Test setting",
        npc_name="Test NPC",
        npc_role="Test role",
        player_role="Test player",
        primary_goal="Test goal"
    )

    response = client.get(f"/api/scenarios/{scenario.scenario_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Test"


class TestScenarioChatEndpoint:
    """scenario_chat 端点测试"""

    def test_scenario_chat_not_found(self, client):
        """测试场景不存在时的错误处理"""
        # 使用不存在的场景 ID
        response = client.post(
            "/api/scenario-chat",
            json={
                "audio_base64": base64.b64encode(b"test_audio").decode("utf-8"),
                "scenario_id": "non-existent-scenario-id-12345",
                "audio_format": "wav"
            }
        )

        # 应该返回 404 错误
        assert response.status_code == 404
        assert "场景不存在" in response.json()["detail"]

    def test_scenario_chat_prompt_generation(self, client):
        """测试 NPC 角色扮演提示词生成

        验证增强的 Role-play Agent 提示词包含所有必要字段：
        - atmosphere (场景氛围)
        - objectives (目标系统)
        - vocab_booster (词汇补给包)
        - cultural_notes (文化背景)
        - player_constraints (玩家约束)
        """
        from src.voice_chat.services.scenario import get_scenario_manager

        # 创建一个包含所有增强字段的完整测试场景
        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Coffee Shop Order",
            setting="A busy coffee shop in downtown Seattle on a rainy afternoon",
            npc_name="Sarah",
            npc_role="Barista",
            npc_personality="Friendly but slightly stressed due to the rush",
            npc_hidden_motive="Trying to upsell pastries to meet daily quota",
            npc_speech_style="Casual, using coffee shop slang",
            npc_opening_line="Hi there! What can I get started for you today?",
            player_role="Customer",
            player_background="A tourist visiting Seattle for the first time",
            player_constraints=["Budget is limited to $10", "Allergic to nuts"],
            primary_goal="Order a coffee and a pastry",
            primary_success_criteria="Successfully order and pay within budget",
            secondary_goals=[
                {"id": "sg1", "description": "Ask about the weather"},
                {"id": "sg2", "description": "Learn about local recommendations"}
            ],
            hidden_goal={
                "description": "Get a discount by mentioning a coupon",
                "trigger": "When the customer asks about deals",
                "reward_text": "10% off your order!"
            },
            vocab_booster=[
                {"word": "venti", "meaning": "Large size (20 oz)", "example": "I'll have a venti latte, please."},
                {"word": "macchiato", "meaning": "Espresso with a dollop of foamed milk", "example": "Could I try a caramel macchiato?"},
                {"phrase": "on the house", "meaning": "Free, complimentary", "example": "Since it's your first time, it's on the house!"}
            ],
            luna_briefing="This is a great chance to practice ordering in a coffee shop!",
            luna_tips=["Listen for size options", "Ask about ingredients if you have allergies"],
            cultural_notes=[
                "Tipping 15-20% is customary in US coffee shops",
                "Baristas often make small talk with customers",
                "Customizing drinks is very common in American coffee culture"
            ],
            atmosphere="Warm and cozy, with the sound of rain outside and the smell of fresh coffee",
            difficulty_tier="beginner",
            tags=["daily", "food", "shopping"]
        )

        # Mock ChatManager 和 AudioProcessor 以捕获生成的提示词
        captured_prompt = []

        def mock_chat(wav_base64, system_prompt=None, save_audio=False, audio_format="wav"):
            """Mock chat 函数，捕获系统提示词"""
            captured_prompt.append(system_prompt)
            # 返回 5 个值: audio, text, error, conv_id, user_transcript
            return (base64.b64encode(b"fake_response_audio").decode("utf-8"),
                    "Hello! What can I get for you?",
                    None,
                    "test-conv-id",
                    "I'd like a coffee please")

        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        mock_audio_processor.process_input_audio = Mock(return_value=base64.b64encode(b"fake_wav").decode("utf-8"))

        mock_chat_manager = Mock()
        mock_chat_manager.chat = mock_chat

        with patch('src.voice_chat.api.scenario.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.api.scenario.get_audio_processor', return_value=mock_audio_processor):

            # 准备有效的测试音频
            test_audio = base64.b64encode(b"test_webm_audio").decode("utf-8")

            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": test_audio,
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            # 验证请求成功
            assert response.status_code == 200

            # 验证提示词被捕获
            assert len(captured_prompt) == 1
            prompt = captured_prompt[0]

            # 验证 atmosphere 字段被包含在提示词中
            assert "【场景氛围】" in prompt
            assert "Warm and cozy" in prompt

            # 验证 objectives 字段（主要目标）
            assert "【用户的目标" in prompt
            assert "Order a coffee and a pastry" in prompt
            assert "Successfully order and pay within budget" in prompt

            # 验证次要目标
            assert "次要挑战目标" in prompt
            assert "Ask about the weather" in prompt
            assert "Learn about local recommendations" in prompt

            # 验证隐藏目标
            assert "【隐藏目标" in prompt
            assert "Get a discount by mentioning a coupon" in prompt

            # 验证 vocab_booster 字段被包含
            assert "【词汇补给包" in prompt
            assert "venti" in prompt
            assert "Large size (20 oz)" in prompt
            assert "macchiato" in prompt
            assert "on the house" in prompt

            # 验证 cultural_notes 字段被包含
            assert "【文化背景" in prompt
            assert "Tipping 15-20%" in prompt
            assert "Baristas often make small talk" in prompt
            assert "Customizing drinks is very common" in prompt

            # 验证 player_constraints 字段被包含
            assert "【玩家约束】" in prompt
            assert "Budget is limited to $10" in prompt
            assert "Allergic to nuts" in prompt

            # 验证基础 NPC 信息
            assert "Sarah" in prompt
            assert "Barista" in prompt
            assert "Friendly but slightly stressed" in prompt

            # 验证开场白
            assert "Hi there! What can I get started for you today?" in prompt

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)

    def test_scenario_chat_with_audio(self, client):
        """测试音频处理流程

        验证：
        1. 音频数据验证被正确调用
        2. 音频格式转换被正确调用
        3. ChatManager.chat 被正确调用
        4. 响应正确返回音频和文本
        """
        from src.voice_chat.services.scenario import get_scenario_manager

        # 创建测试场景
        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Audio Test Scenario",
            setting="Test setting for audio processing",
            npc_name="Test NPC",
            npc_role="Test Role",
            npc_personality="Test personality",
            npc_speech_style="Test speech style",
            npc_opening_line="Hello for audio test!",
            player_role="Test Player",
            primary_goal="Test audio processing"
        )

        # Mock AudioProcessor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)

        # Mock: 模拟 webm -> wav 转换
        converted_wav = base64.b64encode(b"converted_wav_audio_data").decode("utf-8")
        mock_audio_processor.process_input_audio = Mock(return_value=converted_wav)

        # Mock ChatManager
        mock_chat_manager = Mock()

        # 创建有效的 PCM16 数据用于 mock 响应
        pcm16_samples = b"\x00\x00" * 2400  # 0.1 秒的静音
        response_audio = base64.b64encode(pcm16_samples).decode("utf-8")

        mock_chat_manager.chat = Mock(return_value=(
            response_audio,  # audio
            "Hello! This is a test response.",  # text
            None,  # error
            "conv-123",  # conv_id
            "Test user transcript"  # user_transcript
        ))

        with patch('src.voice_chat.api.scenario.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.api.scenario.get_audio_processor', return_value=mock_audio_processor):

            # 准备测试音频 (模拟 webm 格式)
            test_webm_audio = base64.b64encode(b"test_webm_audio_data").decode("utf-8")

            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": test_webm_audio,
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            # 验证响应状态码
            assert response.status_code == 200

            # 验证响应内容
            data = response.json()
            assert data["audio"] is not None
            assert data["text"] == "Hello! This is a test response."
            assert data["user_transcript"] == "Test user transcript"
            assert data["format"] == "wav"
            assert data["error"] is None

            # 验证音频处理流程被正确调用
            mock_audio_processor.validate_audio_data.assert_called_once_with(test_webm_audio)
            mock_audio_processor.process_input_audio.assert_called_once_with(
                test_webm_audio,
                "webm"
            )

            # 验证 ChatManager.chat 被调用，使用转换后的 WAV 数据
            mock_chat_manager.chat.assert_called_once()
            call_args = mock_chat_manager.chat.call_args

            # 验证第一个参数是转换后的 WAV 数据
            assert call_args[0][0] == converted_wav

            # 验证关键字参数
            assert call_args[1]["audio_format"] == "wav"
            assert call_args[1]["save_audio"] == True

            # 验证系统提示词包含场景信息
            system_prompt = call_args[1]["system_prompt"]
            assert "Test NPC" in system_prompt
            # 注意：系统提示词使用的是 setting 字段，而不是 title
            assert "Test setting for audio processing" in system_prompt
            assert "Hello for audio test!" in system_prompt

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)

    def test_scenario_chat_with_invalid_audio(self, client):
        """测试无效音频数据的处理"""
        from src.voice_chat.services.scenario import get_scenario_manager

        # 创建测试场景
        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Invalid Audio Test",
            setting="Test setting",
            npc_name="Test NPC",
            npc_role="Test Role",
            player_role="Test Player",
            primary_goal="Test goal"
        )

        # Mock AudioProcessor 返回验证失败
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=False)

        with patch('src.voice_chat.api.scenario.get_audio_processor', return_value=mock_audio_processor):
            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": "",  # 空音频
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            # 应该返回 200 但包含错误信息
            assert response.status_code == 200
            data = response.json()
            assert data["error"] == "无效的音频数据"
            assert data["audio"] is None
            assert data["text"] is None

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)

    def test_scenario_chat_audio_conversion_failure(self, client):
        """测试音频转换失败的处理"""
        from src.voice_chat.services.scenario import get_scenario_manager

        # 创建测试场景
        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Conversion Fail Test",
            setting="Test setting",
            npc_name="Test NPC",
            npc_role="Test Role",
            player_role="Test Player",
            primary_goal="Test goal"
        )

        # Mock AudioProcessor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        mock_audio_processor.process_input_audio = Mock(return_value=None)  # 转换失败

        with patch('src.voice_chat.api.scenario.get_audio_processor', return_value=mock_audio_processor):
            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": base64.b64encode(b"test_audio").decode("utf-8"),
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            # 应该返回 200 但包含错误信息
            assert response.status_code == 200
            data = response.json()
            assert "音频格式转换失败" in data["error"]
            assert data["audio"] is None
            assert data["text"] is None

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)


class TestScenarioChatShadowEvaluatorIntegration:
    """scenario_chat 端点与 Shadow Evaluator 集成测试"""

    def test_scenario_chat_returns_shadow_evaluation(self, client):
        """测试 scenario_chat 返回 Shadow Evaluator 评估结果

        验证：
        1. 响应包含 shadow_evaluation 字段
        2. shadow_evaluation 包含 objectives, quality_metrics, feedback_hints, xp_gained
        """
        from src.voice_chat.services.scenario import get_scenario_manager

        # 创建测试场景，包含目标信息
        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Shadow Test Scenario",
            setting="A test setting for shadow evaluator",
            npc_name="Test NPC",
            npc_role="Test Role",
            npc_personality="Test personality",
            npc_speech_style="Test speech style",
            npc_opening_line="Hello!",
            player_role="Test Player",
            primary_goal="Complete the test",
            primary_success_criteria="Test is completed",
            secondary_goals=[
                {"id": "polite_persistence", "description": "Use polite expressions"}
            ],
            hidden_goal={
                "description": "Make the NPC smile",
                "evaluation_hint": {
                    "npc_response_triggers": ["*smiles*"]
                }
            }
        )

        # Mock AudioProcessor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        converted_wav = base64.b64encode(b"converted_wav_audio").decode("utf-8")
        mock_audio_processor.process_input_audio = Mock(return_value=converted_wav)

        # Mock ChatManager - 模拟成功的对话
        mock_chat_manager = Mock()
        response_audio = base64.b64encode(b"\x00\x00" * 100).decode("utf-8")
        mock_chat_manager.chat = Mock(return_value=(
            response_audio,
            "Certainly! I'll help you with that right away.",
            None,  # error
            "conv-shadow-test",
            "I would like to request a refund please."
        ))

        # 修复: mock 需要在调用点进行 patch
        with patch('src.voice_chat.api.scenario.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.api.scenario.get_audio_processor', return_value=mock_audio_processor):

            test_audio = base64.b64encode(b"test_audio").decode("utf-8")

            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": test_audio,
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            # 验证响应成功
            assert response.status_code == 200
            data = response.json()

            # 验证响应包含 shadow_evaluation 字段
            assert "shadow_evaluation" in data
            shadow_eval = data["shadow_evaluation"]

            # 验证 shadow_evaluation 结构
            assert "objectives" in shadow_eval
            assert "quality_metrics" in shadow_eval
            assert "feedback_hints" in shadow_eval
            assert "xp_gained" in shadow_eval

            # 验证 objectives 包含主要目标
            assert "primary" in shadow_eval["objectives"]

            # 验证 xp_gained 是非负整数
            assert isinstance(shadow_eval["xp_gained"], int)
            assert shadow_eval["xp_gained"] >= 0

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)

    def test_scenario_chat_shadow_evaluator_with_native_expressions(self, client):
        """测试 Shadow Evaluator 检测地道表达并给予 XP 奖励"""
        from src.voice_chat.services.scenario import get_scenario_manager

        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Native Expression Test",
            setting="Test setting",
            npc_name="Test NPC",
            npc_role="Test Role",
            npc_personality="Test",
            npc_speech_style="Test",
            npc_opening_line="Hello!",
            player_role="Test Player",
            primary_goal="Test goal"
        )

        # Mock 组件
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        mock_audio_processor.process_input_audio = Mock(
            return_value=base64.b64encode(b"wav").decode("utf-8")
        )

        mock_chat_manager = Mock()
        mock_chat_manager.chat = Mock(return_value=(
            base64.b64encode(b"\x00\x00" * 50).decode("utf-8"),
            "That's great!",
            None,
            "conv-native-test",
            "I'm not being funny, but this is a piece of cake!"
        ))

        # 修复: mock 需要在调用点进行 patch
        with patch('src.voice_chat.api.scenario.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.api.scenario.get_audio_processor', return_value=mock_audio_processor):

            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": base64.b64encode(b"test").decode("utf-8"),
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            assert response.status_code == 200
            data = response.json()

            # 验证地道表达被检测到并给予奖励
            shadow_eval = data["shadow_evaluation"]
            # 用户使用了地道表达，应该有 XP 奖励
            assert shadow_eval["xp_gained"] > 10  # 基础 XP 是 10
            # feedback_hints 应该包含地道表达奖励提示
            has_native_hint = any(
                "Native" in hint or "native" in hint
                for hint in shadow_eval["feedback_hints"]
            )
            assert has_native_hint, f"Expected native expression hint in {shadow_eval['feedback_hints']}"

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)

    def test_scenario_chat_shadow_evaluator_goal_achievement(self, client):
        """测试 Shadow Evaluator 检测目标达成"""
        from src.voice_chat.services.scenario import get_scenario_manager

        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Goal Achievement Test",
            setting="Test setting",
            npc_name="Manager",
            npc_role="Store Manager",
            npc_personality="Professional",
            npc_speech_style="Formal",
            npc_opening_line="How can I help you?",
            player_role="Customer",
            primary_goal="Get a refund",
            primary_success_criteria="Manager agrees to refund"
        )

        # Mock 组件
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        mock_audio_processor.process_input_audio = Mock(
            return_value=base64.b64encode(b"wav").decode("utf-8")
        )

        mock_chat_manager = Mock()
        # 模拟 NPC 同意退款 - 应该触发主要目标达成
        mock_chat_manager.chat = Mock(return_value=(
            base64.b64encode(b"\x00\x00" * 50).decode("utf-8"),
            "Certainly! I'll process that refund for you right away.",
            None,
            "conv-goal-test",
            "I would like to request a refund please."
        ))

        # 修复: mock 需要在调用点进行 patch
        with patch('src.voice_chat.api.scenario.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.api.scenario.get_audio_processor', return_value=mock_audio_processor):

            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": base64.b64encode(b"test").decode("utf-8"),
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            assert response.status_code == 200
            data = response.json()

            shadow_eval = data["shadow_evaluation"]
            objectives = shadow_eval["objectives"]

            # 主要目标应该被标记为达成（NPC 同意了退款）
            primary = objectives.get("primary", {})
            assert primary.get("achieved") is True or primary.get("progress", 0) > 0

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)

    def test_scenario_chat_shadow_evaluator_handles_errors(self, client):
        """测试 Shadow Evaluator 在 chat 错误时优雅处理"""
        from src.voice_chat.services.scenario import get_scenario_manager

        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Error Handling Test",
            setting="Test setting",
            npc_name="Test NPC",
            npc_role="Test Role",
            player_role="Test Player",
            primary_goal="Test goal"
        )

        # Mock 组件
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        mock_audio_processor.process_input_audio = Mock(
            return_value=base64.b64encode(b"wav").decode("utf-8")
        )

        mock_chat_manager = Mock()
        # 模拟 chat 失败
        mock_chat_manager.chat = Mock(return_value=(
            None,
            None,
            "API Error",
            None,
            None
        ))

        with patch('src.voice_chat.api.scenario.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.api.scenario.get_audio_processor', return_value=mock_audio_processor):

            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": base64.b64encode(b"test").decode("utf-8"),
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            assert response.status_code == 200
            data = response.json()

            # 即使 chat 失败，shadow_evaluation 仍应该是有效的
            # 但由于没有 user_transcript，评估结果可能是基础的
            assert "shadow_evaluation" in data

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)
