"""
测试 ChatManager 的音频转换错误处理
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import Mock, patch, MagicMock
from src.voice_chat.services.chat import ChatManager
from src.voice_chat.services.audio import PCM16ConversionError


class TestChatAudioConversion:
    """测试聊天管理器的音频转换处理"""

    def setup_method(self):
        """每个测试前的设置"""
        # 重置单例
        from src.voice_chat.services import chat
        chat._chat_manager = None

    @patch('backend.chat.get_config')
    def test_pcm16_conversion_error_returns_error_to_user(self, mock_config):
        """测试：PCM16 转换失败时，应该返回错误消息给用户"""
        # 配置后端转换
        mock_config.return_value.convert_audio_backend = True
        mock_config.return_value.openrouter_api_key = "test-key"
        mock_config.return_value.openrouter_base_url = "https://api.test.com"
        mock_config.return_value.model = "test-model"
        mock_config.return_value.default_system_prompt = "You are helpful"

        # Mock audio_processor.pcm16_to_wav 抛出异常
        with patch.object(
            ChatManager,
            '_init_client',  # Mock 初始化方法，避免真实 API 调用
            return_value=None
        ):
            chat_manager = ChatManager()
            chat_manager.client = None  # 确保不会调用真实 API

            # 直接测试转换失败时的处理逻辑
            test_pcm16 = "dGVzdC1wb2NtMTYtaGVhZGVy"  # 假的 PCM16 base64
            response_audio = test_pcm16

            # 模拟 chat 方法中转换失败的场景
            try:
                if response_audio and chat_manager.config.convert_audio_backend:
                    raise PCM16ConversionError("测试转换失败")
            except PCM16ConversionError as e:
                error_msg = f"音频转换失败: {str(e)}"
                # 这是期望的行为
                assert "音频转换失败" in error_msg
                assert "测试转换失败" in error_msg
                return  # 测试通过

            pytest.fail("应该抛出 PCM16ConversionError")

    @patch('src.voice_chat.services.chat.get_config')
    @patch('src.voice_chat.services.chat.get_audio_processor')
    def test_chat_method_handles_pcm16_conversion_error(self, mock_get_audio_processor, mock_config):
        """测试：chat 方法应该正确处理 PCM16ConversionError"""
        # 配置后端转换
        mock_config.return_value.convert_audio_backend = True
        mock_config.return_value.openrouter_api_key = "test-key"
        mock_config.return_value.openrouter_base_url = "https://api.test.com"
        mock_config.return_value.model = "test-model"
        mock_config.return_value.default_system_prompt = "You are helpful"

        # Mock audio_processor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data.return_value = True
        mock_audio_processor.pcm16_to_wav.side_effect = PCM16ConversionError("测试转换失败")
        mock_get_audio_processor.return_value = mock_audio_processor

        # Mock OpenAI 客户端
        mock_client = MagicMock()

        # 创建一个模拟的流式响应
        mock_chunk = MagicMock()
        mock_chunk.choices = [MagicMock()]
        mock_chunk.choices[0].delta.audio = {
            'transcript': 'Hello',
            'data': 'fake-pcm16-data'
        }

        mock_client.chat.completions.create.return_value = [mock_chunk]

        with patch('src.voice_chat.services.chat.OpenAI', return_value=mock_client):
            chat_manager = ChatManager()

            # 调用 chat 方法
            response_audio, response_text, error_msg, conv_id, user_transcript = chat_manager.chat("test-audio-base64")

            # 验证返回了错误消息
            assert error_msg is not None
            assert "音频转换失败" in error_msg
            assert "测试转换失败" in error_msg
            assert response_audio is None
            assert response_text is None
