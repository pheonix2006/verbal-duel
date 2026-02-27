"""测试 scenario_chat 端点的 secondary_goals 兼容性"""

import base64
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from src.voice_chat.main import app


class TestScenarioChatSecondaryGoals:
    """测试 scenario_chat 端点对 secondary_goals 不同格式的兼容性"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        return TestClient(app)

    def test_scenario_chat_with_dict_secondary_goals(self, client):
        """测试 secondary_goals 为字典格式时不应返回 500 错误

        场景数据中 secondary_goals 可能是 Dict[str, str] 格式：
        {"goal_id": "goal_description", ...}

        测试验证系统能够正确处理这种格式，不会抛出 AttributeError。
        """
        from src.voice_chat.services.scenario import get_scenario_manager

        # 创建测试场景，使用字典格式的 secondary_goals
        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Dict Secondary Goals Test",
            setting="A test setting",
            npc_name="Test NPC",
            npc_role="Test Role",
            npc_personality="Test personality",
            npc_speech_style="Test speech style",
            npc_opening_line="Hello!",
            player_role="Test Player",
            primary_goal="Test goal",
            secondary_goals={
                "polite": "使用礼貌用语",
                "clarification": "主动询问不清楚的地方"
            }
        )

        # Mock AudioProcessor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        converted_wav = base64.b64encode(b"converted_wav_audio").decode("utf-8")
        mock_audio_processor.process_input_audio = Mock(return_value=converted_wav)

        # Mock ChatManager
        mock_chat_manager = Mock()
        response_audio = base64.b64encode(b"\x00\x00" * 100).decode("utf-8")
        mock_chat_manager.chat = Mock(return_value=(
            response_audio,
            "Hello! How can I help you today?",
            None,  # error
            "conv-dict-test",
            "Hi there!"
        ))

        with patch('src.voice_chat.services.chat.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.services.audio.get_audio_processor', return_value=mock_audio_processor):

            # 发送请求
            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": base64.b64encode(b"test_audio").decode("utf-8"),
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            # 验证：不应返回 500 错误
            assert response.status_code != 500, (
                f"scenario_chat 返回 500 错误，说明 secondary_goals 字典格式处理失败: "
                f"{response.json()}"
            )

            # 如果成功，应该返回 200
            assert response.status_code == 200, (
                f"预期返回 200，实际返回 {response.status_code}: {response.json()}"
            )

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)

    def test_scenario_chat_with_list_secondary_goals(self, client):
        """测试 secondary_goals 为列表格式时正常工作

        这是原有的标准格式，应该继续正常工作。
        """
        from src.voice_chat.services.scenario import get_scenario_manager

        # 创建测试场景，使用列表格式的 secondary_goals
        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="List Secondary Goals Test",
            setting="A test setting",
            npc_name="Test NPC",
            npc_role="Test Role",
            npc_personality="Test personality",
            npc_speech_style="Test speech style",
            npc_opening_line="Hello!",
            player_role="Test Player",
            primary_goal="Test goal",
            secondary_goals=[
                {"id": "polite", "description": "使用礼貌用语"},
                {"id": "clarification", "description": "主动询问不清楚的地方"}
            ]
        )

        # Mock AudioProcessor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        converted_wav = base64.b64encode(b"converted_wav_audio").decode("utf-8")
        mock_audio_processor.process_input_audio = Mock(return_value=converted_wav)

        # Mock ChatManager
        mock_chat_manager = Mock()
        response_audio = base64.b64encode(b"\x00\x00" * 100).decode("utf-8")
        mock_chat_manager.chat = Mock(return_value=(
            response_audio,
            "Hello! How can I help you today?",
            None,  # error
            "conv-list-test",
            "Hi there!"
        ))

        with patch('src.voice_chat.services.chat.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.services.audio.get_audio_processor', return_value=mock_audio_processor):

            # 发送请求
            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": base64.b64encode(b"test_audio").decode("utf-8"),
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            # 验证：应返回 200
            assert response.status_code == 200, (
                f"预期返回 200，实际返回 {response.status_code}: {response.json()}"
            )

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)

    def test_scenario_chat_with_empty_secondary_goals(self, client):
        """测试 secondary_goals 为空时正常工作"""
        from src.voice_chat.services.scenario import get_scenario_manager

        # 创建测试场景，空的 secondary_goals
        manager = get_scenario_manager()
        scenario = manager.create_scenario(
            title="Empty Secondary Goals Test",
            setting="A test setting",
            npc_name="Test NPC",
            npc_role="Test Role",
            npc_personality="Test personality",
            npc_speech_style="Test speech style",
            npc_opening_line="Hello!",
            player_role="Test Player",
            primary_goal="Test goal",
            secondary_goals={}
        )

        # Mock AudioProcessor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data = Mock(return_value=True)
        converted_wav = base64.b64encode(b"converted_wav_audio").decode("utf-8")
        mock_audio_processor.process_input_audio = Mock(return_value=converted_wav)

        # Mock ChatManager
        mock_chat_manager = Mock()
        response_audio = base64.b64encode(b"\x00\x00" * 100).decode("utf-8")
        mock_chat_manager.chat = Mock(return_value=(
            response_audio,
            "Hello! How can I help you today?",
            None,  # error
            "conv-empty-test",
            "Hi there!"
        ))

        with patch('src.voice_chat.services.chat.get_chat_manager', return_value=mock_chat_manager), \
             patch('src.voice_chat.services.audio.get_audio_processor', return_value=mock_audio_processor):

            # 发送请求
            response = client.post(
                "/api/scenario-chat",
                json={
                    "audio_base64": base64.b64encode(b"test_audio").decode("utf-8"),
                    "scenario_id": scenario.scenario_id,
                    "audio_format": "webm"
                }
            )

            # 验证：应返回 200
            assert response.status_code == 200

        # 清理测试场景
        manager.delete_scenario(scenario.scenario_id)
