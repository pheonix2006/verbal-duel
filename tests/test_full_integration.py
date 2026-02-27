"""
完整集成测试：模拟 /chat 端点的完整流程

从接收请求、调用 OpenRouter API、转换音频到返回响应的完整流程
"""

import base64
import io
import os
import sys
from unittest.mock import Mock, MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from pydub import AudioSegment
from src.voice_chat.main import app
from src.voice_chat.services.chat import reset_chat_manager
from src.voice_chat.services.audio import reset_audio_processor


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


import tempfile


class TestFullChatFlow:
    """完整聊天流程测试"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)
        reset_chat_manager()
        reset_audio_processor()
        self.mock_db = _create_mock_database()

    def test_chat_with_empty_audio_data(self):
        """测试：API 返回空音频数据时的行为

        这个测试验证当 OpenRouter API 返回空音频数据（空字符串）时，
        后端应该正确处理，不返回空音频给前端。
        """
        from src.voice_chat.services import chat

        # 重置单例
        chat._chat_manager = None

        # Mock OpenAI 客户端
        mock_client = MagicMock()

        # 模拟 API 返回空音频数据（空字符串）
        # 这可能发生在某些边缘情况，比如 API 响应异常
        mock_chunk = MagicMock()
        mock_chunk.choices = [MagicMock()]
        mock_delta = MagicMock()
        mock_delta.audio = {
            'id': 'audio_test123',
            'transcript': 'Hello',
            'data': ''  # 空字符串 - 问题场景
        }
        mock_chunk.choices[0].delta = mock_delta
        mock_client.chat.completions.create.return_value = iter([mock_chunk])

        with patch('src.voice_chat.services.chat.OpenAI', return_value=mock_client):
            with patch('src.voice_chat.services.chat.get_config') as mock_get_config:
                with patch('src.voice_chat.services.chat.database', self.mock_db):
                    mock_config = Mock()
                    mock_config.openrouter_api_key = "test-key"
                    mock_config.openrouter_base_url = "https://api.test.com"
                    mock_config.model = "test-model"
                    mock_config.default_system_prompt = "You are helpful"
                    mock_config.convert_audio_backend = True  # 启用后端转换
                    mock_get_config.return_value = mock_config

                    chat_manager = chat.ChatManager()

                    wav_base64_input = self.create_valid_wav_base64()
                    response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(
                        wav_base64_input,
                        None
                    )

                    print(f"\n空音频数据场景:")
                    print(f"  - response_audio: '{response_audio}'")
                    print(f"  - response_audio 类型: {type(response_audio)}")
                    print(f"  - response_audio 是否为空: {response_audio == ''}")
                    print(f"  - response_text: {response_text}")
                    print(f"  - error: {error}")

                    # 重要：空字符串不应该被返回给前端
                    # 修复后的行为：空音频应该被过滤掉，只返回文本
                    assert error is None, f"空音频不应该返回错误: {error}"
                    # 空字符串应该被转换为 None，或者不应该出现在响应中
                    # 这里我们检查：如果有文本，音频为 None 是可接受的
                    assert response_text is not None, "应该返回文本"
                    # 音频应该是 None，而不是空字符串
                    if response_audio == '':
                        pytest.fail("空音频字符串 '' 不应该被返回给前端，应该是 None")

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()
        reset_audio_processor()

    def create_valid_wav_base64(self) -> str:
        """创建有效的 WAV base64 音频数据"""
        # 创建测试音频
        audio = AudioSegment.silent(duration=500)
        wav_buffer = io.BytesIO()
        audio.export(wav_buffer, format="wav")
        wav_data = wav_buffer.getvalue()

        # 编码为 base64
        return base64.b64encode(wav_data).decode("utf-8")

    def create_pcm16_base64(self, duration_ms: int = 500) -> str:
        """创建 PCM16 base64 音频数据"""
        # 创建测试音频（24000 Hz, 单声道, 16bit）
        audio = AudioSegment.silent(duration=duration_ms, frame_rate=24000)
        audio = audio.set_channels(1)
        audio = audio.set_sample_width(2)

        # 导出为 PCM16
        pcm16_buffer = io.BytesIO()
        audio.export(pcm16_buffer, format="s16le", codec="pcm_s16le")
        pcm16_base64 = base64.b64encode(pcm16_buffer.getvalue()).decode("utf-8")

        return pcm16_base64

    def test_full_chat_flow_with_pcm16_response(self):
        """测试：完整的聊天流程，包括 PCM16 转 WAV"""
        from src.voice_chat.services.chat import ChatManager
        from pydub import AudioSegment
        import io

        # 创建模拟的聊天管理器
        with patch('src.voice_chat.services.chat.get_chat_manager') as mock_get_chat_manager:
            # 创建模拟响应
            mock_chat_manager = Mock(spec=ChatManager)

            # 创建真实的 PCM16 数据并转换
            pcm16_base64 = self.create_pcm16_base64(duration_ms=1000)

            # 模拟 chat 方法返回的数据
            # 这里模拟真实场景：API 返回 PCM16 数据，后端转换为 WAV
            from src.voice_chat.services import audio
            audio._audio_processor = None
            processor = audio.get_audio_processor()

            # 转换 PCM16 到 WAV（模拟后端转换）
            wav_base64 = processor.pcm16_to_wav(pcm16_base64)

            # 验证转换结果
            assert wav_base64 is not None, "WAV 转换不应返回 None"
            assert len(wav_base64) > 0, "WAV 数据不应为空"
            assert wav_base64[:5] == "UklGR", "WAV base64 前缀应该是 'UklGR'"

            # 设置 mock 返回值
            mock_chat_manager.chat.return_value = (
                wav_base64,  # response_audio (WAV 格式)
                "Hello! How can I help you?",  # response_text
                None,  # error
                "test-conv-id",  # conversation_id
                "Test transcript"  # user_transcript
            )
            mock_get_chat_manager.return_value = mock_chat_manager

            # 准备请求数据
            wav_base64_input = self.create_valid_wav_base64()
            request_body = {
                "audio": wav_base64_input,
                "format": "wav"
            }

            # 发送请求
            response = self.client.post("/chat", json=request_body)

            # 验证响应
            assert response.status_code == 200
            data = response.json()

            print(f"\n响应数据:")
            print(f"  - audio 长度: {len(data.get('audio', ''))}")
            print(f"  - audio 前 20 字符: {data.get('audio', '')[:20]}")
            print(f"  - text: {data.get('text')}")
            print(f"  - error: {data.get('error')}")
            print(f"  - format: {data.get('format')}")

            assert data.get("audio") is not None, "应该返回音频数据"
            assert len(data.get("audio", "")) > 0, "音频数据不应为空"
            assert data.get("audio", "")[:5] == "UklGR", "音频应该是有效的 WAV 格式"
            assert data.get("text") is not None, "应该返回文本"
            assert data.get("error") is None, "不应该有错误"
            assert data.get("format") == "wav", "格式应该是 wav"

    def test_chat_with_mock_openai_response(self):
        """测试：使用 Mock OpenAI 响应的聊天流程"""
        from src.voice_chat.services import chat
        from src.voice_chat.services.audio import PCM16ConversionError

        # 重置单例
        chat._chat_manager = None

        # Mock OpenAI 客户端
        mock_client = MagicMock()

        # 创建测试音频数据（PCM16 格式）
        pcm16_base64 = self.create_pcm16_base64(duration_ms=500)

        # 创建模拟的流式响应 chunk
        # 模拟真实 API 返回的音频数据格式
        mock_chunk = MagicMock()
        mock_chunk.choices = [MagicMock()]

        # 设置 delta.audio 为字典格式（真实 API 返回格式）
        mock_delta = MagicMock()
        mock_delta.audio = {
            'id': 'audio_test123',
            'transcript': 'Hello',
            'data': pcm16_base64  # base64 编码的 PCM16 数据
        }
        mock_chunk.choices[0].delta = mock_delta

        # 模拟流式响应
        mock_client.chat.completions.create.return_value = iter([mock_chunk])

        with patch('src.voice_chat.services.chat.OpenAI', return_value=mock_client):
            with patch('src.voice_chat.services.chat.get_config') as mock_get_config:
                with patch('src.voice_chat.services.chat.database', self.mock_db):
                    # 配置
                    mock_config = Mock()
                    mock_config.openrouter_api_key = "test-key"
                    mock_config.openrouter_base_url = "https://api.test.com"
                    mock_config.model = "test-model"
                    mock_config.default_system_prompt = "You are helpful"
                    mock_config.convert_audio_backend = True  # 启用后端转换
                    mock_get_config.return_value = mock_config

                    # 创建聊天管理器
                    chat_manager = chat.ChatManager()

                    # 准备输入音频（WAV 格式）
                    wav_base64_input = self.create_valid_wav_base64()

                    # 调用 chat 方法
                    response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(
                        wav_base64_input,
                        None
                    )

                    print(f"\nChat 方法返回结果:")
                    print(f"  - response_audio 长度: {len(response_audio) if response_audio else 0}")
                    print(f"  - response_audio 前 20 字符: {response_audio[:20] if response_audio else 'N/A'}")
                    print(f"  - response_text: {response_text}")
                    print(f"  - error: {error}")

                    # 验证结果
                    assert error is None, f"不应该有错误: {error}"
                    assert response_audio is not None, "应该返回音频数据"
                    assert len(response_audio) > 0, "音频数据不应为空"

                    # 验证音频是 WAV 格式（后端转换后的结果）
                    assert response_audio[:5] == "UklGR", f"音频应该是 WAV 格式，前缀是 '{response_audio[:5]}'"
                    assert response_text is not None, "应该返回文本"

    def test_chat_without_backend_conversion(self):
        """测试：不启用后端转换时的聊天流程"""
        from src.voice_chat.services import chat

        # 重置单例
        chat._chat_manager = None

        # Mock OpenAI 客户端
        mock_client = MagicMock()

        # 创建测试音频数据
        pcm16_base64 = self.create_pcm16_base64(duration_ms=500)

        mock_chunk = MagicMock()
        mock_chunk.choices = [MagicMock()]
        mock_delta = MagicMock()
        mock_delta.audio = {
            'id': 'audio_test123',
            'transcript': 'Hello',
            'data': pcm16_base64
        }
        mock_chunk.choices[0].delta = mock_delta
        mock_client.chat.completions.create.return_value = iter([mock_chunk])

        with patch('src.voice_chat.services.chat.OpenAI', return_value=mock_client):
            with patch('src.voice_chat.services.chat.get_config') as mock_get_config:
                with patch('src.voice_chat.services.chat.database', self.mock_db):
                    mock_config = Mock()
                    mock_config.openrouter_api_key = "test-key"
                    mock_config.openrouter_base_url = "https://api.test.com"
                    mock_config.model = "test-model"
                    mock_config.default_system_prompt = "You are helpful"
                    mock_config.convert_audio_backend = False  # 禁用后端转换
                    mock_get_config.return_value = mock_config

                    chat_manager = chat.ChatManager()

                    wav_base64_input = self.create_valid_wav_base64()
                    response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(
                        wav_base64_input,
                        None
                    )

                    print(f"\n不启用后端转换时的结果:")
                    print(f"  - response_audio 长度: {len(response_audio) if response_audio else 0}")
                    print(f"  - response_audio 前 20 字符: {response_audio[:20] if response_audio else 'N/A'}")

                    # 不启用转换时，音频应该保持 PCM16 格式（前缀不是 'UklGR'）
                    assert response_audio is not None
                    assert response_audio[:5] != "UklGR", "不启用转换时，音频不应该被转换为 WAV"
                    assert response_text is not None

    def test_pcm16_conversion_error_handling(self):
        """测试：PCM16 转换失败时的错误处理"""
        from src.voice_chat.services import chat
        from src.voice_chat.services.audio import PCM16ConversionError

        # 重置单例
        chat._chat_manager = None

        # Mock OpenAI 客户端
        mock_client = MagicMock()

        # 返回无效的 PCM16 数据（不是有效的 base64）
        mock_chunk = MagicMock()
        mock_chunk.choices = [MagicMock()]
        mock_delta = MagicMock()
        mock_delta.audio = {
            'id': 'audio_test123',
            'transcript': 'Hello',
            'data': 'invalid-base64-data!!!'  # 无效的 base64
        }
        mock_chunk.choices[0].delta = mock_delta
        mock_client.chat.completions.create.return_value = iter([mock_chunk])

        with patch('src.voice_chat.services.chat.OpenAI', return_value=mock_client):
            with patch('src.voice_chat.services.chat.get_config') as mock_get_config:
                with patch('src.voice_chat.services.chat.database', self.mock_db):
                    mock_config = Mock()
                    mock_config.openrouter_api_key = "test-key"
                    mock_config.openrouter_base_url = "https://api.test.com"
                    mock_config.model = "test-model"
                    mock_config.default_system_prompt = "You are helpful"
                    mock_config.convert_audio_backend = True  # 启用后端转换
                    mock_get_config.return_value = mock_config

                    chat_manager = chat.ChatManager()

                    wav_base64_input = self.create_valid_wav_base64()
                    response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(
                        wav_base64_input,
                        None
                    )

                    print(f"\n转换失败时的结果:")
                    print(f"  - response_audio: {response_audio}")
                    print(f"  - response_text: {response_text}")
                    print(f"  - error: {error}")

                    # 应该返回错误消息
                    assert error is not None, "应该返回错误消息"
                    assert "音频转换失败" in error, f"错误消息应该包含转换失败信息: {error}"
                    assert response_audio is None, "转换失败时不应返回音频"
                    assert response_text is None, "转换失败时不应返回文本"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
