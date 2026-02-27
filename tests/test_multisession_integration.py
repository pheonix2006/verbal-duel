"""
多会话管理集成测试
验证 ChatManager 支持多会话的核心功能
"""

import base64
import os
import sys
import tempfile

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient

from src.voice_chat.core import database
from src.voice_chat.services.chat import get_chat_manager, reset_chat_manager
from src.voice_chat.core.database import Base, create_conversation, create_message

# 创建临时数据库目录
TEMP_DB_DIR = tempfile.mkdtemp()
TEMP_DB_PATH = os.path.join(TEMP_DB_DIR, "test_multisession.db")
TEMP_AUDIO_DIR = os.path.join(TEMP_DB_DIR, "audio")
os.makedirs(TEMP_AUDIO_DIR, exist_ok=True)


@pytest.fixture(autouse=True)
def setup_test_db():
    """每个测试前设置临时数据库"""
    # 备份原始路径
    original_db_path = database.DB_PATH
    original_audio_dir = database.AUDIO_DIR
    original_data_dir = database.DATA_DIR

    # 设置临时路径
    database.DATA_DIR = TEMP_DB_DIR
    database.AUDIO_DIR = TEMP_AUDIO_DIR
    database.DB_PATH = TEMP_DB_PATH
    database.DATABASE_URL = f"sqlite:///{TEMP_DB_PATH}"

    # 重新创建引擎
    from sqlalchemy import create_engine
    database.engine = create_engine(
        database.DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=False,
    )
    database.SessionLocal = database.sessionmaker(
        autocommit=False, autoflush=False, bind=database.engine
    )

    # 创建表
    Base.metadata.create_all(bind=database.engine)

    # 重置聊天管理器
    reset_chat_manager()

    # 重新加载 main 模块以使用新数据库
    import importlib
    import main
    importlib.reload(main)

    yield main.app

    # 清理：删除临时文件
    try:
        if os.path.exists(TEMP_DB_PATH):
            os.remove(TEMP_DB_PATH)
    except:
        pass


class TestMultisessionIntegration:
    """多会话管理集成测试"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # 清空表数据
        session = database.SessionLocal()
        try:
            session.query(database.Message).delete()
            session.query(database.Conversation).delete()
            session.commit()
        finally:
            session.close()

        # 重置聊天管理器
        reset_chat_manager()

    def test_chat_manager_has_current_conversation_id(self):
        """测试：ChatManager 有 current_conversation_id 属性"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()
        assert hasattr(manager, 'current_conversation_id')
        assert hasattr(manager, '_conversation_cache')
        assert isinstance(manager._conversation_cache, dict)

    def test_set_current_conversation(self):
        """测试：设置当前会话"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()

        # 创建会话
        conv = create_conversation(title="测试会话")

        # 设置当前会话
        result = manager.set_current_conversation(conv.id)

        assert result is True
        assert manager.get_current_conversation_id() == conv.id

    def test_set_current_conversation_not_found(self):
        """测试：设置不存在的会话返回 False"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()

        result = manager.set_current_conversation("non-existent-id")

        assert result is False

    def test_ensure_current_conversation_creates_new(self):
        """测试：没有当前会话时自动创建"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()

        # 确保没有当前会话
        assert manager.current_conversation_id is None

        # 调用 _ensure_current_conversation
        conv_id = manager._ensure_current_conversation()

        # 应该创建并返回一个会话 ID
        assert conv_id is not None
        assert manager.current_conversation_id == conv_id

    def test_prepare_messages_with_conversation_id(self):
        """测试：使用指定会话 ID 准备消息"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()

        # 创建会话
        conv = create_conversation(title="测试")

        # 准备消息（模拟音频数据）
        fake_audio = base64.b64encode(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00").decode("utf-8")

        messages, conv_id = manager._prepare_messages(fake_audio, None, conv.id)

        assert conv_id == conv.id
        assert len(messages) >= 2  # 至少有系统提示词和用户消息

    def test_conversation_cache(self):
        """测试：会话缓存功能"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()

        # 创建会话并添加消息
        conv = create_conversation(title="缓存测试")
        create_message(conv.id, "user", "问题1")
        create_message(conv.id, "assistant", "回答1")

        # 设置为当前会话（应该加载到缓存）
        manager.set_current_conversation(conv.id)

        # 检查缓存
        assert conv.id in manager._conversation_cache
        assert len(manager._conversation_cache[conv.id]) == 2

    def test_clear_history_uses_current_conversation(self):
        """测试：清空历史使用当前会话"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()

        # 创建会话并添加消息
        conv = create_conversation(title="清空测试")
        create_message(conv.id, "user", "测试消息")

        # 设置为当前会话
        manager.set_current_conversation(conv.id)

        # 清空历史
        manager.clear_history()

        # 验证消息已清空
        messages = database.get_messages_by_conversation(conv.id)
        assert len(messages) == 0

    def test_get_history_summary_with_conversation(self):
        """测试：获取指定会话的历史摘要"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()

        # 创建会话并添加消息
        conv = create_conversation(title="摘要测试")
        create_message(conv.id, "user", "问题")
        create_message(conv.id, "assistant", "回答")

        # 获取历史摘要
        summary = manager.get_history_summary(conv.id)

        assert len(summary) == 2
        assert summary[0]["role"] == "user"
        assert summary[0]["content"] == "问题"
        assert summary[1]["role"] == "assistant"
        assert summary[1]["content"] == "回答"

    def test_multiple_conversations_isolated(self):
        """测试：多个会话之间隔离"""
        from src.voice_chat.services.chat import ChatManager
        manager = ChatManager()

        # 创建两个会话
        conv1 = create_conversation(title="会话1")
        create_message(conv1.id, "user", "消息1")

        conv2 = create_conversation(title="会话2")
        create_message(conv2.id, "user", "消息2")

        # 切换到会话1
        manager.set_current_conversation(conv1.id)
        summary1 = manager.get_history_summary()

        # 切换到会话2
        manager.set_current_conversation(conv2.id)
        summary2 = manager.get_history_summary()

        # 验证隔离
        assert len(summary1) == 1
        assert summary1[0]["content"] == "消息1"
        assert len(summary2) == 1
        assert summary2[0]["content"] == "消息2"

    def test_audio_file_saved_to_conversation_directory(self):
        """测试：音频文件保存到会话目录"""
        from src.voice_chat.services.chat import ChatManager
        import os

        manager = ChatManager()

        # 创建会话
        conv = create_conversation(title="音频测试")

        # 模拟音频数据
        fake_audio = base64.b64encode(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00").decode("utf-8")

        # 保存音频
        audio_path = manager._save_audio_file(conv.id, "msg123", fake_audio, "user")

        # 验证路径格式
        assert f"data/audio/{conv.id}/msg123.wav" in audio_path

        # 验证文件存在
        full_path = os.path.join(database.DATA_DIR, audio_path.replace("data/", ""))
        assert os.path.exists(full_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
