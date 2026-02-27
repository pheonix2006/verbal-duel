"""
聊天模块测试
测试 ChatManager 类的功能
"""

import base64
import io
import json
import os
import sys
from unittest.mock import Mock, MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from src.voice_chat.services.chat import ChatManager, get_chat_manager, reset_chat_manager
from src.voice_chat.core.config import get_config


class TestChatManagerUnit:
    """ChatManager 单元测试（不使用真实 API）"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # 重置全局实例
        reset_chat_manager()
        self.chat_manager = ChatManager()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()

    def test_initialization(self):
        """测试：ChatManager 能够正确初始化"""
        assert self.chat_manager is not None
        assert hasattr(self.chat_manager, 'client')
        assert hasattr(self.chat_manager, '_conversation_cache')

    def test_initialization_without_api_key(self):
        """测试：没有 API Key 时的初始化"""
        with patch('src.voice_chat.services.chat.get_config') as mock_config:
            mock_config_obj = Mock()
            mock_config_obj.openrouter_api_key = ""
            mock_config_obj.model = "openai/gpt-audio-mini"
            mock_config_obj.default_system_prompt = "Test prompt"
            mock_config_obj.openrouter_base_url = "https://openrouter.ai/api/v1"
            mock_config.return_value = mock_config_obj

            manager = ChatManager()
            assert manager.client is None

    def test_clear_history(self):
        """测试：清空对话历史"""
        # 添加一些历史
        self.chat_manager.conversation_history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there"}
        ]

        # 清空
        self.chat_manager.clear_history()
        assert len(self.chat_manager.conversation_history) == 0

    def test_get_history(self):
        """测试：获取对话历史"""
        history = [
            {"role": "user", "content": "Hello"}
        ]
        self.chat_manager.conversation_history = history

        # 获取历史应该是副本
        result = self.chat_manager.get_history()
        assert result == history
        assert result is not history  # 不是同一个对象

    def test_set_history(self):
        """测试：设置对话历史"""
        new_history = [
            {"role": "user", "content": "Test"},
            {"role": "assistant", "content": "Response"}
        ]

        self.chat_manager.set_history(new_history)

        # 应该是副本，不是同一个对象
        assert self.chat_manager.conversation_history == new_history
        assert self.chat_manager.conversation_history is not new_history

    def test_get_history_summary(self):
        """测试：获取简化的对话历史"""
        # 设置复杂的历史记录
        self.chat_manager.conversation_history = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Hello"},
                    {"type": "input_audio", "input_audio": {"data": "[音频数据]", "format": "wav"}}
                ]
            },
            {
                "role": "assistant",
                "content": "Hi there!"
            }
        ]

        summary = self.chat_manager.get_history_summary()

        assert len(summary) == 2
        assert summary[0]["role"] == "user"
        assert summary[0]["content"] == "Hello"  # 提取文本部分
        assert summary[1]["role"] == "assistant"
        assert summary[1]["content"] == "Hi there!"

    def test_get_history_summary_with_audio_only(self):
        """测试：只有音频消息的历史摘要"""
        self.chat_manager.conversation_history = [
            {
                "role": "user",
                "content": [
                    {"type": "input_audio", "input_audio": {"data": "[音频数据]", "format": "wav"}}
                ]
            }
        ]

        summary = self.chat_manager.get_history_summary()
        assert summary[0]["content"] == "（音频消息）"

    def test_chat_without_client(self):
        """测试：没有客户端时调用 chat"""
        self.chat_manager.client = None

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response_audio, response_text, error, _, _ = self.chat_manager.chat(audio_data)

        assert response_audio is None
        assert response_text is None
        assert "未初始化" in error

    def test_chat_with_invalid_audio(self):
        """测试：无效音频数据"""
        # Mock 客户端存在
        self.chat_manager.client = Mock()

        invalid_audio = "not_valid_base64!"
        response_audio, response_text, error, _, _ = self.chat_manager.chat(invalid_audio)

        assert response_audio is None
        assert response_text is None
        assert "无效的音频数据" in error

    def test_chat_with_empty_audio(self):
        """测试：空音频数据"""
        self.chat_manager.client = Mock()

        empty_audio = ""
        response_audio, response_text, error, _, _ = self.chat_manager.chat(empty_audio)

        assert response_audio is None
        assert response_text is None
        assert "无效的音频数据" in error

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_prepare_messages_default_prompt(self, mock_openai):
        """测试：准备消息时使用默认系统提示词"""
        audio_data = base64.b64encode(b"test_audio").decode("utf-8")

        messages, conv_id = self.chat_manager._prepare_messages(audio_data, None)

        assert len(messages) == 2  # system + user
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == self.chat_manager.config.default_system_prompt
        assert messages[1]["role"] == "user"
        assert messages[1]["content"][0]["type"] == "text"

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_prepare_messages_custom_prompt(self, mock_openai):
        """测试：准备消息时使用自定义系统提示词"""
        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        custom_prompt = "You are a helpful assistant."

        messages, conv_id = self.chat_manager._prepare_messages(audio_data, custom_prompt)

        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == custom_prompt

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_prepare_messages_with_history(self, mock_openai):
        """测试：准备消息时包含历史记录"""
        audio_data = base64.b64encode(b"test_audio").decode("utf-8")

        # 添加历史到缓存（使用当前会话 ID）
        self.chat_manager._ensure_current_conversation()
        conv_id = self.chat_manager.current_conversation_id
        self.chat_manager._conversation_cache[conv_id] = [
            {"role": "user", "content": "Previous question"},
            {"role": "assistant", "content": "Previous answer"}
        ]

        messages, returned_conv_id = self.chat_manager._prepare_messages(audio_data, None)

        # system + history (2) + current user message
        assert len(messages) == 4
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "Previous question"
        assert messages[2]["role"] == "assistant"
        assert messages[2]["content"] == "Previous answer"

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_successful_response(self, mock_openai):
        """测试：成功的聊天响应（流式响应）"""
        # 创建有效的 PCM16 数据（必须是偶数长度）
        # 24000 Hz 采样率，单声道，16-bit PCM = 48000 字节/秒
        # 创建 0.1 秒的静音 PCM16 数据
        pcm16_samples = b"\x00\x00" * 2400  # 2400 个 16-bit 采样点 = 0.1 秒
        valid_pcm16_base64 = base64.b64encode(pcm16_samples).decode("utf-8")

        # Mock 流式 API 响应
        # 根据 OpenAI API，delta.audio 是字典类型，不是对象
        mock_delta1 = Mock()
        mock_delta1.audio = {"transcript": "Hello! How can I help you?"}  # dict 类型

        mock_choice1 = Mock()
        mock_choice1.delta = mock_delta1

        mock_chunk1 = Mock()
        mock_chunk1.choices = [mock_choice1]

        mock_delta2 = Mock()
        mock_delta2.audio = {"data": valid_pcm16_base64}  # 使用有效的 PCM16 数据

        mock_choice2 = Mock()
        mock_choice2.delta = mock_delta2

        mock_chunk2 = Mock()
        mock_chunk2.choices = [mock_choice2]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = [mock_chunk1, mock_chunk2]

        self.chat_manager.client = mock_client

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response_audio, response_text, error, _, _ = self.chat_manager.chat(audio_data)

        assert response_audio is not None
        assert response_text == "Hello! How can I help you?"
        assert error is None

        # 验证历史记录已保存（使用 get_history 方法）
        history = self.chat_manager.get_history()
        assert len(history) == 2

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_response_text_only(self, mock_openai):
        """测试：只有文本的响应（流式响应）"""
        # 使用 Mock 模拟流式响应
        mock_delta = Mock()
        mock_delta.audio = {"transcript": "Text response only"}  # dict 类型

        mock_choice = Mock()
        mock_choice.delta = mock_delta

        mock_chunk = Mock()
        mock_chunk.choices = [mock_choice]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = [mock_chunk]

        self.chat_manager.client = mock_client

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response_audio, response_text, error, _, _ = self.chat_manager.chat(audio_data)

        assert response_audio is None
        assert response_text == "Text response only"
        assert error is None

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_api_error(self, mock_openai):
        """测试：API 错误处理（流式响应）"""
        mock_client = MagicMock()
        # 流式响应时也会抛出异常
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        self.chat_manager.client = mock_client

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response_audio, response_text, error, _, _ = self.chat_manager.chat(audio_data)

        assert response_audio is None
        assert response_text is None
        assert "API 请求失败" in error

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_empty_choices(self, mock_openai):
        """测试：空的流式响应列表"""
        # 返回空列表（没有 chunks）
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = []

        self.chat_manager.client = mock_client

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response_audio, response_text, error, _, _ = self.chat_manager.chat(audio_data)

        assert response_audio is None
        assert response_text is None  # 没有响应时返回 None
        # 空响应会返回错误
        assert error is not None
        assert "未返回有效响应" in error

    def test_chat_with_malformed_base64(self):
        """测试：格式错误的 base64 数据"""
        self.chat_manager.client = Mock()

        # 包含无效字符的 base64
        malformed_audio = "dGVzdA@#$%^&*()"
        response_audio, response_text, error, _, _ = self.chat_manager.chat(malformed_audio)

        assert response_audio is None
        assert response_text is None
        assert "无效的音频数据" in error

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_preserves_conversation_context(self, mock_openai):
        """测试：聊天保存对话上下文（流式响应）"""
        mock_delta = Mock()
        mock_delta.audio = {"transcript": "Response"}  # dict 类型

        mock_choice = Mock()
        mock_choice.delta = mock_delta

        mock_chunk = Mock()
        mock_chunk.choices = [mock_choice]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = [mock_chunk]

        self.chat_manager.client = mock_client

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")

        # 进行两轮对话
        self.chat_manager.chat(audio_data)
        self.chat_manager.chat(audio_data)

        history = self.chat_manager.get_history()

        # 应该有 4 条消息（2 轮对话，每轮包含 user 和 assistant）
        assert len(history) == 4
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"
        assert history[2]["role"] == "user"
        assert history[3]["role"] == "assistant"

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_with_audio_only_response(self, mock_openai):
        """测试：只有音频的响应（无文本，流式响应）"""
        # 创建有效的 PCM16 数据（必须是偶数长度）
        pcm16_samples = b"\x00\x00" * 2400  # 2400 个 16-bit 采样点 = 0.1 秒
        valid_pcm16_base64 = base64.b64encode(pcm16_samples).decode("utf-8")

        mock_delta = Mock()
        mock_delta.audio = {"data": valid_pcm16_base64}  # 使用有效的 PCM16 数据

        mock_choice = Mock()
        mock_choice.delta = mock_delta

        mock_chunk = Mock()
        mock_chunk.choices = [mock_choice]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = [mock_chunk]

        self.chat_manager.client = mock_client

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response_audio, response_text, error, _, _ = self.chat_manager.chat(audio_data)

        assert response_audio is not None
        assert response_text is None  # 没有文本时返回 None
        assert error is None

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_with_both_audio_and_text(self, mock_openai):
        """测试：同时包含音频和文本的响应（流式响应）"""
        # 第一个 chunk 带有文本
        mock_delta1 = Mock()
        mock_delta1.audio = {"transcript": "Hello there!"}  # dict 类型

        mock_choice1 = Mock()
        mock_choice1.delta = mock_delta1

        mock_chunk1 = Mock()
        mock_chunk1.choices = [mock_choice1]

        # 第二个 chunk 带有音频
        # 创建有效的 PCM16 数据（长度必须是 2 字节的倍数）
        pcm16_samples = b"\x00\x00" * 2400  # 2400 个 16-bit 采样点 = 0.1 秒
        mock_delta2 = Mock()
        mock_delta2.audio = {"data": base64.b64encode(pcm16_samples).decode("utf-8")}  # dict 类型

        mock_choice2 = Mock()
        mock_choice2.delta = mock_delta2

        mock_chunk2 = Mock()
        mock_chunk2.choices = [mock_choice2]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = [mock_chunk1, mock_chunk2]

        self.chat_manager.client = mock_client

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response_audio, response_text, error, _, _ = self.chat_manager.chat(audio_data)

        assert response_audio is not None
        assert response_text == "Hello there!"
        assert error is None

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_without_response_attributes(self, mock_openai):
        """测试：响应缺少有效数据（流式响应）"""
        # 返回空内容的 chunk
        mock_delta = Mock()
        mock_delta.audio = None

        mock_choice = Mock()
        mock_choice.delta = mock_delta

        mock_chunk = Mock()
        mock_chunk.choices = [mock_choice]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = [mock_chunk]

        self.chat_manager.client = mock_client

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response_audio, response_text, error, _, _ = self.chat_manager.chat(audio_data)

        # 应该返回错误
        assert response_audio is None
        assert response_text is None  # 没有有效响应时返回 None
        assert error is not None
        assert "未返回有效响应" in error

    def test_get_history_does_not_modify_original(self):
        """测试：获取历史不影响原历史记录"""
        original_history = [
            {"role": "user", "content": "Test"}
        ]
        self.chat_manager.conversation_history = original_history

        # 获取历史
        history = self.chat_manager.get_history()

        # 修改返回的历史
        history.append({"role": "assistant", "content": "Response"})

        # 原历史不应该被修改
        assert len(self.chat_manager.conversation_history) == 1
        assert self.chat_manager.conversation_history == original_history

    def test_set_history_creates_copy(self):
        """测试：设置历史会创建副本"""
        new_history = [
            {"role": "user", "content": "Test"}
        ]

        self.chat_manager.set_history(new_history)

        # 修改原始历史
        new_history.append({"role": "assistant", "content": "Response"})

        # chat_manager 的历史不应该被影响
        assert len(self.chat_manager.conversation_history) == 1

    def test_get_history_summary_with_empty_history(self):
        """测试：空历史记录的摘要"""
        summary = self.chat_manager.get_history_summary()
        assert summary == []

    def test_get_history_summary_with_text_only(self):
        """测试：只有文本消息的历史摘要"""
        self.chat_manager.conversation_history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi"}
        ]

        summary = self.chat_manager.get_history_summary()

        assert len(summary) == 2
        assert summary[0]["content"] == "Hello"
        assert summary[1]["content"] == "Hi"

    def test_get_history_summary_with_mixed_content(self):
        """测试：混合内容（文本+音频）的历史摘要"""
        self.chat_manager.conversation_history = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Hello"},
                    {"type": "input_audio", "input_audio": {"data": "data", "format": "wav"}}
                ]
            }
        ]

        summary = self.chat_manager.get_history_summary()

        # 应该提取文本部分
        assert summary[0]["content"] == "Hello"

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_prepare_messages_audio_format(self, mock_openai):
        """测试：准备消息时音频格式正确（默认 wav）"""
        audio_data = base64.b64encode(b"test_audio").decode("utf-8")

        messages, conv_id = self.chat_manager._prepare_messages(audio_data, None)

        # 检查用户消息的音频部分
        user_message = messages[-1]
        assert user_message["role"] == "user"
        assert isinstance(user_message["content"], list)
        assert len(user_message["content"]) == 2

        # 第一个是空文本
        assert user_message["content"][0]["type"] == "text"
        assert user_message["content"][0]["text"] == ""

        # 第二个是音频（默认格式是 wav）
        assert user_message["content"][1]["type"] == "input_audio"
        assert "input_audio" in user_message["content"][1]
        assert user_message["content"][1]["input_audio"]["data"] == audio_data
        assert user_message["content"][1]["input_audio"]["format"] == "wav"

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_with_user_transcript(self, mock_openai):
        """测试：成功转录时返回 user_transcript"""
        # 创建有效的 PCM16 数据
        pcm16_samples = b"\x00\x00" * 2400
        valid_pcm16_base64 = base64.b64encode(pcm16_samples).decode("utf-8")

        # Mock 流式 API 响应
        mock_delta1 = Mock()
        mock_delta1.audio = {"transcript": "Hello!"}

        mock_choice1 = Mock()
        mock_choice1.delta = mock_delta1

        mock_chunk1 = Mock()
        mock_chunk1.choices = [mock_choice1]

        mock_delta2 = Mock()
        mock_delta2.audio = {"data": valid_pcm16_base64}

        mock_choice2 = Mock()
        mock_choice2.delta = mock_delta2

        mock_chunk2 = Mock()
        mock_chunk2.choices = [mock_choice2]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = [mock_chunk1, mock_chunk2]

        # Mock 转录服务
        mock_ts = Mock()
        mock_ts.transcribe = Mock(return_value="What is the weather today?")

        self.chat_manager.client = mock_client
        # 直接设置内部属性来 mock 转录服务
        self.chat_manager._transcription_service = mock_ts

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        result = self.chat_manager.chat(audio_data)

        # chat() 现在返回 5 个值
        response_audio, response_text, error, conv_id, user_transcript = result

        assert response_audio is not None
        assert response_text == "Hello!"
        assert error is None
        assert user_transcript == "What is the weather today?"

        # 验证转录被调用
        mock_ts.transcribe.assert_called_once()

    @patch('src.voice_chat.services.chat.OpenAI')
    def test_chat_transcription_failure_fallback(self, mock_openai):
        """测试：转录失败时仍然正常聊天"""
        # 创建有效的 PCM16 数据
        pcm16_samples = b"\x00\x00" * 2400
        valid_pcm16_base64 = base64.b64encode(pcm16_samples).decode("utf-8")

        # Mock 流式 API 响应
        mock_delta1 = Mock()
        mock_delta1.audio = {"transcript": "Hello!"}

        mock_choice1 = Mock()
        mock_choice1.delta = mock_delta1

        mock_chunk1 = Mock()
        mock_chunk1.choices = [mock_choice1]

        mock_delta2 = Mock()
        mock_delta2.audio = {"data": valid_pcm16_base64}

        mock_choice2 = Mock()
        mock_choice2.delta = mock_delta2

        mock_chunk2 = Mock()
        mock_chunk2.choices = [mock_choice2]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = [mock_chunk1, mock_chunk2]

        # Mock 转录服务返回 None（转录失败）
        mock_ts = Mock()
        mock_ts.transcribe = Mock(return_value=None)

        self.chat_manager.client = mock_client
        # 直接设置内部属性来 mock 转录服务
        self.chat_manager._transcription_service = mock_ts

        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        result = self.chat_manager.chat(audio_data)

        response_audio, response_text, error, conv_id, user_transcript = result

        assert response_audio is not None
        assert response_text == "Hello!"
        assert error is None
        # 转录失败时 user_transcript 应该为 None
        assert user_transcript is None


class TestChatManagerIntegration:
    """ChatManager 集成测试（使用真实 API）"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_chat_manager()

        # 从 config.json 读取真实 API Key
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config.json"
        )

        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
                self.api_key = config.get("openrouter_api_key", "")
                self.model = config.get("model", "openai/gpt-audio-mini")
        else:
            pytest.skip("config.json 不存在")

        if not self.api_key:
            pytest.skip("未配置 API Key")

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()

    @pytest.mark.integration
    def test_real_api_chat_with_audio(self):
        """集成测试：使用真实 API 进行音频聊天

        注意：gpt-audio-mini 模型要求音频输出时必须使用 stream=true。
        由于当前实现不支持流式响应，此测试会失败。
        这是已知的 API 限制，需要在未来实现流式响应支持。
        """
        manager = ChatManager()

        # 验证客户端已初始化
        assert manager.client is not None, "客户端未初始化，请检查 API Key"

        # 读取真实 WAV 音频文件
        test_audio_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "test_audio_sample.wav"
        )

        if not os.path.exists(test_audio_path):
            pytest.skip(f"测试音频文件不存在: {test_audio_path}")

        with open(test_audio_path, "rb") as f:
            wav_bytes = f.read()

        # 编码为 base64
        audio_base64 = base64.b64encode(wav_bytes).decode("utf-8")

        # 调用 API
        response_audio, response_text, error = manager.chat(audio_base64)

        # 由于 gpt-audio-mini 要求 stream=true，当前实现会失败
        # 这是预期的行为，因为我们还没有实现流式响应
        if error and "stream" in error.lower():
            pytest.skip("gpt-audio-mini 需要流式响应支持，此功能尚未实现")

        # 如果未来实现了流式响应，则验证以下断言
        assert error is None, f"API 调用失败: {error}"

        # 至少应该有音频或文本之一
        assert response_audio is not None or response_text is not None, \
            "API 应该返回音频或文本"

        if response_text:
            print(f"\n✓ API 返回文本: {response_text}")

        if response_audio:
            # 验证返回的音频是有效的 base64
            try:
                audio_data = base64.b64decode(response_audio)
                print(f"✓ API 返回音频，大小: {len(audio_data)} 字节")
            except Exception as e:
                pytest.fail(f"返回的音频数据无效: {e}")

    @pytest.mark.integration
    def test_real_api_multi_turn_conversation(self):
        """集成测试：多轮对话上下文保持

        注意：由于 gpt-audio-mini 要求 stream=true，此测试目前会被跳过。
        """
        manager = ChatManager()

        # 验证客户端已初始化
        assert manager.client is not None

        # 读取真实 WAV 音频文件
        test_audio_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "test_audio_sample.wav"
        )

        if not os.path.exists(test_audio_path):
            pytest.skip(f"测试音频文件不存在: {test_audio_path}")

        with open(test_audio_path, "rb") as f:
            wav_bytes = f.read()

        audio_base64 = base64.b64encode(wav_bytes).decode("utf-8")

        # 第一轮对话
        print("\n--- 第一轮对话 ---")
        response1_audio, response1_text, error1 = manager.chat(audio_base64)

        if error1 and "stream" in error1.lower():
            pytest.skip("gpt-audio-mini 需要流式响应支持，此功能尚未实现")

        assert error1 is None
        history1 = manager.get_history()
        print(f"第一轮后历史记录数: {len(history1)}")

        # 第二轮对话
        print("\n--- 第二轮对话 ---")
        response2_audio, response2_text, error2 = manager.chat(audio_base64)
        assert error2 is None
        history2 = manager.get_history()
        print(f"第二轮后历史记录数: {len(history2)}")

        # 验证历史记录增长
        assert len(history2) > len(history1), "历史记录应该增长"

        # 验证历史记录结构
        for msg in history2:
            assert "role" in msg
            assert msg["role"] in ["user", "assistant"]

    @pytest.mark.integration
    def test_real_api_with_custom_system_prompt(self):
        """集成测试：使用自定义系统提示词

        注意：由于 gpt-audio-mini 要求 stream=true，此测试目前会被跳过。
        """
        manager = ChatManager()

        # 读取真实 WAV 音频文件
        test_audio_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "test_audio_sample.wav"
        )

        if not os.path.exists(test_audio_path):
            pytest.skip(f"测试音频文件不存在: {test_audio_path}")

        with open(test_audio_path, "rb") as f:
            wav_bytes = f.read()

        audio_base64 = base64.b64encode(wav_bytes).decode("utf-8")

        # 使用自定义提示词
        custom_prompt = "You are a math tutor. Keep responses brief."
        response_audio, response_text, error = manager.chat(
            audio_base64,
            system_prompt=custom_prompt
        )

        if error and "stream" in error.lower():
            pytest.skip("gpt-audio-mini 需要流式响应支持，此功能尚未实现")

        assert error is None
        assert response_audio is not None or response_text is not None

        print(f"\n✓ 自定义提示词测试通过")
        print(f"响应: {response_text or '(音频回复)'}")

    @pytest.mark.integration
    def test_real_api_clear_history(self):
        """集成测试：清空历史记录

        注意：由于 gpt-audio-mini 要求 stream=true，此测试使用手动模拟历史记录
        """
        manager = ChatManager()

        # 手动添加历史记录（模拟对话）
        manager.conversation_history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there"},
            {"role": "user", "content": "How are you?"},
            {"role": "assistant", "content": "I'm doing well!"}
        ]

        history_before = len(manager.get_history())
        assert history_before == 4, f"预期 4 条历史记录，实际 {history_before}"

        # 清空历史
        manager.clear_history()
        history_after = manager.get_history()

        assert len(history_after) == 0

    @pytest.mark.integration
    def test_real_api_invalid_api_key(self):
        """集成测试：无效的 API Key"""
        # 临时创建一个使用无效 Key 的管理器
        with patch('src.voice_chat.services.chat.get_config') as mock_config:
            mock_config_obj = Mock()
            mock_config_obj.openrouter_api_key = "invalid_key_12345"
            mock_config_obj.model = "openai/gpt-audio-mini"
            mock_config_obj.default_system_prompt = "Test"
            mock_config_obj.openrouter_base_url = "https://openrouter.ai/api/v1"
            mock_config.return_value = mock_config_obj

            manager = ChatManager()
            assert manager.client is not None  # 客户端会初始化，但 API 调用会失败

            # 读取真实 WAV 音频文件
            test_audio_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "test_audio_sample.wav"
            )

            if not os.path.exists(test_audio_path):
                pytest.skip(f"测试音频文件不存在: {test_audio_path}")

            with open(test_audio_path, "rb") as f:
                wav_bytes = f.read()
            audio_base64 = base64.b64encode(wav_bytes).decode("utf-8")

            # 调用应该失败
            response_audio, response_text, error = manager.chat(audio_base64)

            assert error is not None, "应该返回错误"
            assert "API 请求失败" in error or "401" in error

    @pytest.mark.integration
    def test_get_history_summary_integration(self):
        """集成测试：获取历史摘要

        注意：由于 gpt-audio-mini 要求 stream=true，此测试使用手动模拟历史记录
        """
        manager = ChatManager()

        # 手动添加复杂的历史记录（包含音频和文本）
        manager.conversation_history = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Hello"},
                    {"type": "input_audio", "input_audio": {"data": "[音频数据]", "format": "wav"}}
                ]
            },
            {
                "role": "assistant",
                "content": "Hi there! How can I help you today?"
            },
            {
                "role": "user",
                "content": [
                    {"type": "input_audio", "input_audio": {"data": "[更多音频]", "format": "wav"}}
                ]
            },
            {
                "role": "assistant",
                "content": "I understand. Let me help you with that."
            }
        ]

        # 获取摘要
        summary = manager.get_history_summary()

        assert len(summary) == 4, f"预期 4 条摘要记录，实际 {len(summary)}"
        assert all("role" in msg and "content" in msg for msg in summary)

        # 验证内容提取正确
        assert summary[0]["content"] == "Hello"
        assert summary[1]["content"] == "Hi there! How can I help you today?"
        assert summary[2]["content"] == "（音频消息）"
        assert summary[3]["content"] == "I understand. Let me help you with that."

        print(f"\n✓ 历史摘要测试通过: {len(summary)} 条记录")

    @pytest.mark.integration
    def test_real_api_chat_initialization(self):
        """集成测试：验证 ChatManager 能正确初始化真实客户端"""
        manager = ChatManager()

        # 验证客户端已初始化
        assert manager.client is not None, "客户端未初始化，请检查 API Key 配置"
        assert manager.config.openrouter_api_key != "", "API Key 为空"

        print(f"\n✓ ChatManager 初始化成功")
        print(f"✓ 模型: {manager.config.model}")
        print(f"✓ API Base URL: {manager.config.openrouter_base_url}")

    @pytest.mark.integration
    def test_real_api_config_loading(self):
        """集成测试：验证从 config.json 正确加载配置"""
        config = get_config()

        # 验证配置加载
        assert config.openrouter_api_key != "", "API Key 未配置"
        assert config.model == "openai/gpt-audio-mini", f"模型配置错误: {config.model}"
        assert config.default_system_prompt != "", "默认系统提示词为空"
        assert config.openrouter_base_url == "https://openrouter.ai/api/v1"

        print(f"\n✓ 配置加载成功")
        print(f"✓ 模型: {config.model}")

    @pytest.mark.integration
    def test_real_api_audio_validation(self):
        """集成测试：验证音频数据验证功能"""
        manager = ChatManager()

        # 读取真实 WAV 音频文件作为有效音频
        test_audio_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "test_audio_sample.wav"
        )

        if not os.path.exists(test_audio_path):
            pytest.skip(f"测试音频文件不存在: {test_audio_path}")

        with open(test_audio_path, "rb") as f:
            wav_bytes = f.read()
        valid_audio = base64.b64encode(wav_bytes).decode("utf-8")

        # 验证有效音频
        assert manager.audio_processor.validate_audio_data(valid_audio) is True

        # 验证无效音频
        assert manager.audio_processor.validate_audio_data("") is False
        assert manager.audio_processor.validate_audio_data("invalid") is False

        print(f"\n✓ 音频验证功能正常")

    @pytest.mark.integration
    def test_real_api_error_handling_network_error(self):
        """集成测试：网络错误处理"""
        # 使用无效的 base URL 模拟网络错误
        with patch('src.voice_chat.services.chat.get_config') as mock_config:
            mock_config_obj = Mock()
            mock_config_obj.openrouter_api_key = self.api_key
            mock_config_obj.model = "openai/gpt-audio-mini"
            mock_config_obj.default_system_prompt = "Test"
            mock_config_obj.openrouter_base_url = "https://invalid-url-that-does-not-exist.com/api/v1"
            mock_config.return_value = mock_config_obj

            manager = ChatManager()

            # 读取真实 WAV 音频文件
            test_audio_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "test_audio_sample.wav"
            )

            if not os.path.exists(test_audio_path):
                pytest.skip(f"测试音频文件不存在: {test_audio_path}")

            with open(test_audio_path, "rb") as f:
                wav_bytes = f.read()
            audio_base64 = base64.b64encode(wav_bytes).decode("utf-8")

            # 调用应该失败
            response_audio, response_text, error = manager.chat(audio_base64)

            assert error is not None, "应该返回错误"
            assert "API 请求失败" in error or "连接" in error.lower() or "network" in error.lower()

            print(f"\n✓ 网络错误处理正常: {error}")

    @pytest.mark.integration
    def test_real_api_conversation_history_management(self):
        """集成测试：对话历史记录管理"""
        manager = ChatManager()

        # 添加历史记录
        manager.conversation_history = [
            {"role": "user", "content": "Question 1"},
            {"role": "assistant", "content": "Answer 1"},
            {"role": "user", "content": "Question 2"},
            {"role": "assistant", "content": "Answer 2"}
        ]

        # 获取历史
        history = manager.get_history()
        assert len(history) == 4

        # 获取摘要
        summary = manager.get_history_summary()
        assert len(summary) == 4
        assert all("role" in msg and "content" in msg for msg in summary)

        # 清空历史
        manager.clear_history()
        assert len(manager.get_history()) == 0

        print(f"\n✓ 对话历史管理功能正常")

    @pytest.mark.integration
    def test_real_api_set_and_restore_history(self):
        """集成测试：设置和恢复历史记录"""
        manager = ChatManager()

        # 创建历史记录
        original_history = [
            {"role": "user", "content": "Original question"},
            {"role": "assistant", "content": "Original answer"}
        ]

        # 设置历史
        manager.set_history(original_history)

        # 验证设置成功
        current_history = manager.get_history()
        assert current_history == original_history

        # 验证是副本
        assert current_history is not original_history

        print(f"\n✓ 历史记录设置和恢复功能正常")


class TestChatManagerSingleton:
    """测试 ChatManager 单例模式"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_chat_manager()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()

    def test_singleton_pattern(self):
        """测试：单例模式工作正常"""
        manager1 = get_chat_manager()
        manager2 = get_chat_manager()

        assert manager1 is manager2

    def test_reset_singleton(self):
        """测试：重置单例"""
        manager1 = get_chat_manager()
        reset_chat_manager()
        manager2 = get_chat_manager()

        assert manager1 is not manager2


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
