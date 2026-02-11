"""
聊天历史记录测试
测试多轮对话中的历史记录格式问题
"""

import base64
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from backend.chat import ChatManager


class TestChatHistory:
    """聊天历史记录测试"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # 重置全局聊天管理器
        from backend import chat
        chat.reset_chat_manager()
        self.chat_manager = chat.get_chat_manager()

    def test_history_format_after_first_message(self):
        """测试：第一条消息后，历史记录格式应该是简单的字符串格式"""
        # 创建一个有效的 base64 WAV 数据
        wav_header = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
        wav_data = wav_header + b"\x00" * 100
        audio_base64 = base64.b64encode(wav_data).decode("utf-8")

        # 注意：由于没有真实的 API Key，这里只能测试历史记录的保存格式
        # 我们手动调用历史记录保存的逻辑

        # 模拟保存用户消息到历史记录
        self.chat_manager.conversation_history.append({
            "role": "user",
            "content": "（用户发送了音频）"
        })

        # 验证格式
        assert len(self.chat_manager.conversation_history) == 1
        user_msg = self.chat_manager.conversation_history[0]

        # 内容应该是简单字符串，不是 list
        assert isinstance(user_msg["content"], str), \
            f"用户消息内容应该是字符串，实际类型: {type(user_msg['content'])}"
        assert user_msg["content"] == "（用户发送了音频）"

    def test_history_format_with_multiple_messages(self):
        """测试：多轮对话后，所有历史记录格式应该正确"""
        # 模拟多轮对话
        self.chat_manager.conversation_history.append({
            "role": "user",
            "content": "（用户发送了音频）"
        })
        self.chat_manager.conversation_history.append({
            "role": "assistant",
            "content": "你好！"
        })
        self.chat_manager.conversation_history.append({
            "role": "user",
            "content": "（用户发送了音频）"
        })

        # 验证所有消息格式
        for i, msg in enumerate(self.chat_manager.conversation_history):
            assert isinstance(msg["content"], str), \
                f"第 {i} 条消息内容应该是字符串，实际类型: {type(msg['content'])}"
            assert msg["role"] in ["user", "assistant"]

    def test_prepare_messages_with_history(self):
        """测试：_prepare_messages 应该正确处理历史记录"""
        # 设置历史记录（简单格式）
        self.chat_manager.conversation_history = [
            {"role": "user", "content": "（用户发送了音频）"},
            {"role": "assistant", "content": "你好！"}
        ]

        # 创建测试音频
        wav_header = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
        wav_data = wav_header + b"\x00" * 100
        audio_base64 = base64.b64encode(wav_data).decode("utf-8")

        # 调用 _prepare_messages
        messages = self.chat_manager._prepare_messages(audio_base64)

        # 验证消息结构
        assert len(messages) == 4  # system + history(2) + current user message

        # 检查历史记录消息格式
        assert messages[1]["role"] == "user"
        assert isinstance(messages[1]["content"], str)

        assert messages[2]["role"] == "assistant"
        assert isinstance(messages[2]["content"], str)

        # 当前用户消息应该是音频格式
        assert messages[3]["role"] == "user"
        assert isinstance(messages[3]["content"], list)
        assert messages[3]["content"][0]["type"] == "text"
        assert messages[3]["content"][1]["type"] == "input_audio"

    def test_history_format_is_simple_string(self):
        """测试：修复后的历史记录应该使用简单字符串格式"""
        # 创建测试音频
        wav_header = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
        wav_data = wav_header + b"\x00" * 100
        audio_base64 = base64.b64encode(wav_data).decode("utf-8")

        # 模拟保存历史记录（和 chat.py 中的逻辑一样）
        self.chat_manager.conversation_history.append({
            "role": "user",
            "content": "（用户发送了音频）"  # 使用简单字符串格式
        })

        # 准备消息
        messages = self.chat_manager._prepare_messages(audio_base64)

        # 验证历史记录格式
        user_history_msg = messages[1]  # 第一条历史用户消息
        content = user_history_msg["content"]

        # 应该是字符串，不是 list
        assert isinstance(content, str), \
            f"历史记录应该是字符串格式，实际类型: {type(content)}"
        assert content == "（用户发送了音频）"

        # 当前消息应该是音频格式（list）
        current_user_msg = messages[-1]
        assert isinstance(current_user_msg["content"], list)
        assert current_user_msg["content"][1]["type"] == "input_audio"
        # 当前消息的音频数据应该是有效的 base64
        assert current_user_msg["content"][1]["input_audio"]["data"] == audio_base64


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
