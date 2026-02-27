"""
端到端测试：验证完整的音频转换流程

测试场景：
1. API 返回 PCM16 数据
2. 后端配置 convert_audio_backend=True
3. 验证返回给前端的是 WAV 格式
"""

import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import base64
import pytest
from unittest.mock import Mock, patch, MagicMock
from src.voice_chat.services.chat import ChatManager
from src.voice_chat.services.audio import AudioProcessor, PCM16ConversionError


def _create_mock_database():
    """创建 mock 数据库操作"""
    mock_db = MagicMock()

    # Mock create_conversation
    mock_conv = Mock()
    mock_conv.id = "test-conv-id"
    mock_conv.title = "Test Conversation"
    mock_conv.system_prompt = None
    mock_db.create_conversation.return_value = mock_conv

    # Mock create_message
    mock_msg = Mock()
    mock_msg.id = "test-msg-id"
    mock_db.create_message.return_value = mock_msg

    # Mock get_conversation
    mock_db.get_conversation.return_value = None

    # Mock get_messages
    mock_db.get_messages.return_value = []

    # Mock get_audio_dir
    mock_db.get_audio_dir.return_value = tempfile.gettempdir()

    return mock_db


class TestE2EAudioConversion:
    """端到端音频转换测试"""

    def setup_method(self):
        """每个测试前的设置"""
        # 重置单例
        from src.voice_chat.services import chat
        from src.voice_chat.core import config
        chat._chat_manager = None
        config._config = None
        # 创建 mock 数据库
        self.mock_db = _create_mock_database()

    def create_pcm16_audio_base64(self, duration_ms: int = 100) -> str:
        """
        创建模拟的 PCM16 音频数据 (base64 编码)

        Args:
            duration_ms: 音频持续时间（毫秒）

        Returns:
            base64 编码的 PCM16 数据
        """
        from pydub import AudioSegment
        import io

        # 创建静音音频
        audio = AudioSegment.silent(duration=duration_ms, frame_rate=24000)
        audio = audio.set_channels(1)
        audio = audio.set_sample_width(2)  # 16bit

        # 导出为 PCM16 (s16le 格式)
        pcm16_buffer = io.BytesIO()
        audio.export(pcm16_buffer, format="s16le")
        pcm16_bytes = pcm16_buffer.getvalue()

        # base64 编码
        return base64.b64encode(pcm16_bytes).decode("utf-8")

    @patch('src.voice_chat.services.transcription.TranscriptionService')
    @patch('src.voice_chat.services.chat.get_config')
    @patch('src.voice_chat.services.chat.OpenAI')
    def test_full_flow_with_backend_conversion(self, mock_openai, mock_get_config, mock_transcription_service_class):
        """测试：完整流程，后端转换 PCM16 到 WAV"""

        # 配置 mock config
        mock_config = Mock()
        mock_config.openrouter_api_key = "test-key"
        mock_config.openrouter_base_url = "https://api.test.com"
        mock_config.model = "test-model"
        mock_config.default_system_prompt = "You are helpful"
        mock_config.convert_audio_backend = True
        mock_get_config.return_value = mock_config

        # Mock 转录服务返回真正的字符串
        mock_transcription_service = Mock()
        mock_transcription_service.transcribe = Mock(return_value="Hello, this is a test transcript")
        mock_transcription_service_class.return_value = mock_transcription_service

        # 模拟 API 响应
        mock_stream_response = MagicMock()
        mock_stream_response.__iter__ = Mock(side_effect=self._mock_stream_iterator)

        mock_client = Mock()
        mock_client.chat.completions.create = Mock(return_value=mock_stream_response)
        mock_openai.return_value = mock_client

        # 使用 mock 数据库
        with patch('src.voice_chat.services.chat.database', self.mock_db):
            # 创建 ChatManager
            chat_manager = ChatManager()

            # 输入音频（必须是有效的 WAV，因为 chat 方法内部会处理）
            processor = AudioProcessor()
            test_pcm16 = self.create_pcm16_audio_base64(100)
            # 先转成 WAV 作为输入（模拟用户上传）
            import io
            from pydub import AudioSegment
            audio = AudioSegment.silent(duration=100, frame_rate=24000)
            audio = audio.set_channels(1)
            audio = audio.set_sample_width(2)
            wav_buffer = io.BytesIO()
            audio.export(wav_buffer, format="wav")
            wav_bytes = wav_buffer.getvalue()
            input_audio = base64.b64encode(wav_bytes).decode("utf-8")

            # 调用 chat
            response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(input_audio)

            # 验证结果
            print(f"\n[测试结果]")
            print(f"  - response_audio: {response_audio is not None}")
            print(f"  - response_text: {response_text}")
            print(f"  - error: {error}")

            assert error is None, f"不应该有错误: {error}"
            assert response_audio is not None, "应该有音频数据"

            # 验证返回的是 WAV 格式
            decoded = base64.b64decode(response_audio)
            assert decoded[:4] == b'RIFF', "返回的音频应该是 WAV 格式（以 RIFF 开头）"
            assert decoded[8:12] == b'WAVE', "返回的音频应该有 WAVE 标识"

            print("  ✓ 返回的是有效的 WAV 格式")

    def _mock_stream_iterator(self):
        """模拟流式响应迭代器"""
        # 创建一个模拟的音频 chunk
        from pydub import AudioSegment
        import io
        import base64

        audio = AudioSegment.silent(duration=100, frame_rate=24000)
        audio = audio.set_channels(1)
        audio = audio.set_sample_width(2)

        # 直接获取原始 PCM16 数据（无需 export）
        # AudioSegment 内部就是 PCM16 格式，直接导出 raw bytes
        pcm16_bytes = audio.raw_data
        pcm16_base64 = base64.b64encode(pcm16_bytes).decode("utf-8")
        pcm16_base64 = base64.b64encode(pcm16_bytes).decode("utf-8")

        # 模拟 chunk
        mock_chunk = Mock()
        mock_choice = Mock()
        mock_delta = Mock()

        # delta.audio 是一个字典
        mock_delta.audio = {
            'transcript': 'Hello',
            'data': pcm16_base64
        }

        mock_choice.delta = mock_delta
        mock_chunk.choices = [mock_choice]

        yield mock_chunk

    @patch('src.voice_chat.services.chat.get_config')
    @patch('src.voice_chat.services.chat.OpenAI')
    def test_pcm16_conversion_error_returns_error(self, mock_openai, mock_get_config):
        """测试：PCM16 转换失败时应该返回错误"""

        # 配置 mock config
        mock_config = Mock()
        mock_config.openrouter_api_key = "test-key"
        mock_config.openrouter_base_url = "https://api.test.com"
        mock_config.model = "test-model"
        mock_config.default_system_prompt = "You are helpful"
        mock_config.convert_audio_backend = True
        mock_get_config.return_value = mock_config

        # 模拟 API 返回无效的 PCM16 数据
        mock_stream_response = MagicMock()

        # 修改迭代器返回无效数据
        def invalid_iterator():
            mock_chunk = Mock()
            mock_choice = Mock()
            mock_delta = Mock()

            # 无效的 base64 数据（太短）
            mock_delta.audio = {
                'transcript': 'Hello',
                'data': 'abc123'  # 无效的 PCM16 base64
            }

            mock_choice.delta = mock_delta
            mock_chunk.choices = [mock_choice]
            yield mock_chunk

        mock_stream_response.__iter__ = Mock(side_effect=invalid_iterator)

        mock_client = Mock()
        mock_client.chat.completions.create = Mock(return_value=mock_stream_response)
        mock_openai.return_value = mock_client

        # 使用 mock 数据库
        with patch('src.voice_chat.services.chat.database', self.mock_db):
            # 创建 ChatManager
            chat_manager = ChatManager()

            # 输入音频
            import io
            from pydub import AudioSegment
            audio = AudioSegment.silent(duration=100, frame_rate=24000)
            audio = audio.set_channels(1)
            audio = audio.set_sample_width(2)
            wav_buffer = io.BytesIO()
            audio.export(wav_buffer, format="wav")
            wav_bytes = wav_buffer.getvalue()
            input_audio = base64.b64encode(wav_bytes).decode("utf-8")

            # 调用 chat
            response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(input_audio)

            # 验证结果
            print(f"\n[测试结果]")
            print(f"  - response_audio: {response_audio}")
            print(f"  - response_text: {response_text}")
            print(f"  - error: {error}")

            assert error is not None, "应该返回错误"
            assert "音频转换失败" in error, "错误消息应该包含 '音频转换失败'"
            assert response_audio is None, "音频应该是 None"

            print("  ✓ 正确返回了转换错误")
