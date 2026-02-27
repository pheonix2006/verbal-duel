"""
转录服务测试
测试 TranscriptionService 类的功能

注意：转录服务现在使用 Chat Completions API 而非独立的 Transcription API，
因为 OpenRouter 不支持 /audio/transcriptions 端点。
"""

import base64
import os
import sys
from unittest.mock import Mock, MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest


class TestTranscriptionServiceUnit:
    """TranscriptionService 单元测试（不使用真实 API）"""

    def test_transcribe_audio_success(self):
        """
        测试：正常转录音频

        场景：Mock OpenAI client 返回转录结果
        预期：返回正确的转录文字
        """
        from src.voice_chat.services.transcription import TranscriptionService

        # 创建 mock client
        mock_client = Mock()

        # Mock chat.completions.create 返回值（使用 Chat Completions API）
        mock_message = Mock()
        mock_message.content = "Hello, this is a test transcription."
        mock_choice = Mock()
        mock_choice.message = mock_message
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        # 创建服务实例
        service = TranscriptionService(client=mock_client)

        # 创建有效的 base64 音频数据
        audio_base64 = base64.b64encode(b"fake_audio_data").decode("utf-8")

        # 调用转录方法
        result = service.transcribe(audio_base64, audio_format="wav")

        # 验证结果
        assert result == "Hello, this is a test transcription."

        # 验证 API 调用参数
        mock_client.chat.completions.create.assert_called_once()
        call_args = mock_client.chat.completions.create.call_args
        assert call_args.kwargs["model"] == "google/gemini-2.5-flash-lite"

    def test_transcribe_audio_api_error(self):
        """
        测试：API 错误时的处理

        场景：API 调用抛出异常
        预期：返回 None（优雅降级）
        """
        from src.voice_chat.services.transcription import TranscriptionService

        # 创建 mock client，模拟 API 错误
        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        # 创建服务实例
        service = TranscriptionService(client=mock_client)

        # 创建有效的 base64 音频数据
        audio_base64 = base64.b64encode(b"fake_audio_data").decode("utf-8")

        # 调用转录方法
        result = service.transcribe(audio_base64)

        # 验证返回 None（优雅降级）
        assert result is None

    def test_transcribe_audio_invalid_format(self):
        """
        测试：无效音频格式

        场景：传入空数据或无效数据
        预期：返回 None
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        service = TranscriptionService(client=mock_client)

        # 测试空数据
        result = service.transcribe("")
        assert result is None

        # 测试 None
        result = service.transcribe(None)
        assert result is None

    def test_transcribe_audio_webm_format(self):
        """
        测试：webm 格式音频

        场景：传入 webm 格式
        预期：自动转换为 wav 格式调用 API
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = "Webm audio transcribed"
        mock_choice = Mock()
        mock_choice.message = mock_message
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        service = TranscriptionService(client=mock_client)
        audio_base64 = base64.b64encode(b"fake_webm_data").decode("utf-8")

        result = service.transcribe(audio_base64, audio_format="webm")

        # 验证结果
        assert result == "Webm audio transcribed"

        # 验证 API 调用使用了 wav 格式（webm 映射到 wav）
        call_args = mock_client.chat.completions.create.call_args
        message_content = call_args.kwargs["messages"][0]["content"]
        audio_part = message_content[1]
        assert audio_part["input_audio"]["format"] == "wav"

    def test_transcribe_audio_wav_format(self):
        """
        测试：wav 格式音频

        场景：传入 wav 格式
        预期：正确调用 API
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = "Wav audio transcribed"
        mock_choice = Mock()
        mock_choice.message = mock_message
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        service = TranscriptionService(client=mock_client)
        audio_base64 = base64.b64encode(b"fake_wav_data").decode("utf-8")

        result = service.transcribe(audio_base64, audio_format="wav")

        assert result == "Wav audio transcribed"

        # 验证 API 调用使用了 wav 格式
        call_args = mock_client.chat.completions.create.call_args
        message_content = call_args.kwargs["messages"][0]["content"]
        audio_part = message_content[1]
        assert audio_part["input_audio"]["format"] == "wav"

    def test_transcribe_audio_mp3_format(self):
        """
        测试：mp3 格式音频

        场景：传入 mp3 格式
        预期：正确调用 API
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = "Mp3 audio transcribed"
        mock_choice = Mock()
        mock_choice.message = mock_message
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        service = TranscriptionService(client=mock_client)
        audio_base64 = base64.b64encode(b"fake_mp3_data").decode("utf-8")

        result = service.transcribe(audio_base64, audio_format="mp3")

        assert result == "Mp3 audio transcribed"

    def test_transcribe_audio_custom_model(self):
        """
        测试：自定义模型

        场景：使用自定义模型名称
        预期：使用指定的模型
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = "Custom model transcription"
        mock_choice = Mock()
        mock_choice.message = mock_message
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        service = TranscriptionService(client=mock_client, model="openai/gpt-4o")
        audio_base64 = base64.b64encode(b"fake_audio").decode("utf-8")

        result = service.transcribe(audio_base64)

        assert result == "Custom model transcription"
        call_args = mock_client.chat.completions.create.call_args
        assert call_args.kwargs["model"] == "openai/gpt-4o"

    def test_transcribe_audio_empty_response(self):
        """
        测试：API 返回空响应

        场景：API 返回空的选择列表
        预期：返回 None
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = []
        mock_client.chat.completions.create.return_value = mock_response

        service = TranscriptionService(client=mock_client)
        audio_base64 = base64.b64encode(b"fake_audio").decode("utf-8")

        result = service.transcribe(audio_base64)

        assert result is None

    def test_transcribe_audio_whitespace_only_response(self):
        """
        测试：API 返回仅包含空白字符的响应

        场景：转录结果只有空白字符
        预期：返回 None
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = "   \n\t  "
        mock_choice = Mock()
        mock_choice.message = mock_message
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        service = TranscriptionService(client=mock_client)
        audio_base64 = base64.b64encode(b"fake_audio").decode("utf-8")

        result = service.transcribe(audio_base64)

        assert result is None

    def test_transcribe_audio_network_timeout(self):
        """
        测试：网络超时

        场景：API 调用超时
        预期：返回 None（优雅降级）
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = TimeoutError("Network timeout")

        service = TranscriptionService(client=mock_client)
        audio_base64 = base64.b64encode(b"fake_audio").decode("utf-8")

        result = service.transcribe(audio_base64)

        assert result is None

    def test_transcribe_audio_rate_limit_error(self):
        """
        测试：API 限流错误

        场景：API 返回 429 限流错误
        预期：返回 None（优雅降级）
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("Rate limit exceeded")

        service = TranscriptionService(client=mock_client)
        audio_base64 = base64.b64encode(b"fake_audio").decode("utf-8")

        result = service.transcribe(audio_base64)

        assert result is None

    def test_transcribe_audio_default_format(self):
        """
        测试：默认音频格式

        场景：不传入格式参数
        预期：使用默认的 wav 格式
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = "Default format transcription"
        mock_choice = Mock()
        mock_choice.message = mock_message
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        service = TranscriptionService(client=mock_client)
        audio_base64 = base64.b64encode(b"fake_audio").decode("utf-8")

        # 不传格式参数
        result = service.transcribe(audio_base64)

        assert result == "Default format transcription"

        # 验证使用了默认的 wav 格式
        call_args = mock_client.chat.completions.create.call_args
        message_content = call_args.kwargs["messages"][0]["content"]
        audio_part = message_content[1]
        assert audio_part["input_audio"]["format"] == "wav"

    def test_transcription_service_initialization(self):
        """
        测试：服务初始化

        场景：创建服务实例
        预期：正确设置客户端和模型
        """
        from src.voice_chat.services.transcription import TranscriptionService

        mock_client = Mock()

        # 默认模型
        service = TranscriptionService(client=mock_client)
        assert service.client == mock_client
        assert service.model == "google/gemini-2.5-flash-lite"

        # 自定义模型
        service = TranscriptionService(client=mock_client, model="custom-model")
        assert service.model == "custom-model"


class TestTranscriptionServiceIntegration:
    """TranscriptionService 集成测试（使用真实 API）"""

    @pytest.mark.skip(reason="需要真实 API Key，仅在手动测试时运行")
    def test_real_api_transcription(self):
        """
        测试：真实 API 转录

        场景：使用真实的 OpenRouter API
        预期：返回转录结果
        """
        from openai import OpenAI
        from src.voice_chat.core.config import get_config
        from src.voice_chat.services.transcription import TranscriptionService

        config = get_config()

        if not config.openrouter_api_key:
            pytest.skip("未设置 OpenRouter API Key")

        client = OpenAI(
            api_key=config.openrouter_api_key,
            base_url=config.openrouter_base_url
        )

        service = TranscriptionService(client=client)

        # 使用测试音频文件（如果存在）
        audio_base64 = base64.b64encode(b"fake_audio_data_for_testing").decode("utf-8")

        result = service.transcribe(audio_base64, audio_format="wav")

        # 注意：由于使用的是假音频数据，这个测试可能会失败
        # 真实测试应该使用真实的音频文件
        assert result is not None, "转录失败，返回 None"
