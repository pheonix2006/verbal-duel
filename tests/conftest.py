"""
pytest 配置文件

提供测试隔离的通用 fixtures
"""

import os
import sys
import tempfile

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import Mock, patch, MagicMock


@pytest.fixture
def mock_database():
    """
    Mock 数据库操作，确保测试隔离

    这个 fixture 用于需要调用 ChatManager 但不需要真实数据库的测试
    """
    from src.voice_chat.core import database

    # 保存原始函数
    original_create_conversation = database.create_conversation
    original_create_message = database.create_message
    original_get_conversation = database.get_conversation
    original_get_messages = database.get_messages

    # 创建 mock 函数
    def mock_create_conversation(title=None, system_prompt=None):
        mock_conv = Mock()
        mock_conv.id = "test-conv-id"
        mock_conv.title = title or "Test Conversation"
        mock_conv.system_prompt = system_prompt
        return mock_conv

    def mock_create_message(conversation_id, role, content, audio_path=None):
        mock_msg = Mock()
        mock_msg.id = "test-msg-id"
        mock_msg.conversation_id = conversation_id
        mock_msg.role = role
        mock_msg.content = content
        mock_msg.audio_path = audio_path
        return mock_msg

    def mock_get_conversation(conversation_id):
        return None  # 返回 None 表示会话不存在

    def mock_get_messages(conversation_id):
        return []

    # 替换函数
    database.create_conversation = mock_create_conversation
    database.create_message = mock_create_message
    database.get_conversation = mock_get_conversation
    database.get_messages = mock_get_messages

    yield database

    # 恢复原始函数
    database.create_conversation = original_create_conversation
    database.create_message = original_create_message
    database.get_conversation = original_get_conversation
    database.get_messages = original_get_messages


@pytest.fixture
def reset_singletons():
    """
    重置所有单例状态

    在每个测试前后重置 ChatManager 和 AudioProcessor 单例
    """
    from src.voice_chat.services import chat, audio
    from src.voice_chat.core import config

    # 测试前重置
    chat._chat_manager = None
    audio._audio_processor = None
    config._config = None

    yield

    # 测试后重置
    chat._chat_manager = None
    audio._audio_processor = None
    config._config = None
