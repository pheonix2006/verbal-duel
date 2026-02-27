"""
数据库模块测试
测试 SQLAlchemy ORM 和 CRUD 操作
"""

import os
import sys
import tempfile

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.voice_chat.core.database import Base, Conversation, Message


class TestDatabase:
    """数据库模块测试"""

    @classmethod
    def setup_class(cls):
        """整个测试类运行一次的设置"""
        # 创建内存数据库引擎
        cls.test_engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
        )

        # 创建所有表
        Base.metadata.create_all(bind=cls.test_engine)

        # 创建测试会话工厂
        cls.TestSessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=cls.test_engine
        )

    @classmethod
    def teardown_class(cls):
        """整个测试类结束后的清理"""
        Base.metadata.drop_all(bind=cls.test_engine)

    def setup_method(self):
        """每个测试方法前的设置"""
        # 替换 SessionLocal
        from src.voice_chat.core import database
        database.SessionLocal = self.TestSessionLocal
        database.engine = self.test_engine

        # 清空表数据
        session = self.TestSessionLocal()
        try:
            session.query(Message).delete()
            session.query(Conversation).delete()
            session.commit()
        finally:
            session.close()

    def test_init_db_creates_tables(self):
        """测试：初始化数据库应该创建所有表"""
        from sqlalchemy import inspect
        inspector = inspect(self.test_engine)
        tables = inspector.get_table_names()

        assert "conversations" in tables
        assert "messages" in tables

    def test_conversation_model_columns(self):
        """测试：Conversation 模型应该有正确的列"""
        from sqlalchemy import inspect

        mapper = inspect(Conversation)
        columns = [c.key for c in mapper.columns]

        assert "id" in columns
        assert "title" in columns
        assert "system_prompt" in columns
        assert "created_at" in columns
        assert "updated_at" in columns

    def test_message_model_columns(self):
        """测试：Message 模型应该有正确的列"""
        from sqlalchemy import inspect

        mapper = inspect(Message)
        columns = [c.key for c in mapper.columns]

        assert "id" in columns
        assert "conversation_id" in columns
        assert "role" in columns
        assert "content" in columns
        assert "audio_path" in columns
        assert "created_at" in columns

    def test_create_conversation(self):
        """测试：创建会话"""
        from src.voice_chat.core.database import create_conversation

        conversation = create_conversation(
            title="测试会话",
            system_prompt="你是一个助手"
        )

        assert conversation.id is not None
        assert conversation.title == "测试会话"
        assert conversation.system_prompt == "你是一个助手"
        assert conversation.created_at is not None
        assert conversation.updated_at is not None

    def test_create_conversation_without_optional_fields(self):
        """测试：创建会话时不提供可选字段"""
        from src.voice_chat.core.database import create_conversation

        conversation = create_conversation()

        assert conversation.id is not None
        assert conversation.title is None
        assert conversation.system_prompt is None

    def test_get_conversation(self):
        """测试：获取指定会话"""
        from src.voice_chat.core.database import create_conversation, get_conversation

        # 创建会话
        created = create_conversation(title="获取测试")

        # 获取会话
        found = get_conversation(created.id)

        assert found is not None
        assert found.id == created.id
        assert found.title == "获取测试"

    def test_get_conversation_not_found(self):
        """测试：获取不存在的会话返回 None"""
        from src.voice_chat.core.database import get_conversation

        found = get_conversation("non-existent-id")
        assert found is None

    def test_get_all_conversations(self):
        """测试：获取所有会话"""
        from src.voice_chat.core.database import create_conversation, get_all_conversations

        # 创建多个会话
        conv1 = create_conversation(title="会话1")
        conv2 = create_conversation(title="会话2")
        conv3 = create_conversation(title="会话3")

        # 获取所有会话
        conversations = get_all_conversations()

        assert len(conversations) == 3
        titles = [c.title for c in conversations]
        assert "会话1" in titles
        assert "会话2" in titles
        assert "会话3" in titles

    def test_get_all_conversations_ordering(self):
        """测试：获取所有会话应该按更新时间倒序"""
        from src.voice_chat.core.database import create_conversation, get_all_conversations, update_conversation
        import time

        # 按顺序创建会话
        conv1 = create_conversation(title="第一个")
        time.sleep(1.1)  # SQLite 时间精度是秒
        conv2 = create_conversation(title="第二个")
        time.sleep(1.1)
        conv3 = create_conversation(title="第三个")

        conversations = get_all_conversations()

        # 应该按更新时间倒序
        assert conversations[0].id == conv3.id
        assert conversations[1].id == conv2.id
        assert conversations[2].id == conv1.id

    def test_update_conversation_title(self):
        """测试：更新会话标题"""
        from src.voice_chat.core.database import create_conversation, update_conversation

        conv = create_conversation(title="原标题")

        updated = update_conversation(conv.id, title="新标题")

        assert updated is not None
        assert updated.title == "新标题"
        assert updated.id == conv.id

    def test_update_conversation_system_prompt(self):
        """测试：更新会话系统提示词"""
        from src.voice_chat.core.database import create_conversation, update_conversation

        conv = create_conversation(system_prompt="原提示词")

        updated = update_conversation(conv.id, system_prompt="新提示词")

        assert updated is not None
        assert updated.system_prompt == "新提示词"

    def test_update_conversation_not_found(self):
        """测试：更新不存在的会话返回 None"""
        from src.voice_chat.core.database import update_conversation

        result = update_conversation("non-existent-id", title="新标题")
        assert result is None

    def test_delete_conversation(self):
        """测试：删除会话"""
        from src.voice_chat.core.database import create_conversation, delete_conversation, get_conversation

        conv = create_conversation(title="待删除")

        # 删除会话
        result = delete_conversation(conv.id)
        assert result is True

        # 验证已删除
        found = get_conversation(conv.id)
        assert found is None

    def test_delete_conversation_not_found(self):
        """测试：删除不存在的会话返回 False"""
        from src.voice_chat.core.database import delete_conversation

        result = delete_conversation("non-existent-id")
        assert result is False

    def test_create_message(self):
        """测试：创建消息"""
        from src.voice_chat.core.database import create_conversation, create_message

        conv = create_conversation(title="测试会话")

        message = create_message(
            conversation_id=conv.id,
            role="user",
            content="你好",
        )

        assert message.id is not None
        assert message.conversation_id == conv.id
        assert message.role == "user"
        assert message.content == "你好"
        assert message.audio_path is None
        assert message.created_at is not None

    def test_create_message_with_audio(self):
        """测试：创建带音频路径的消息"""
        from src.voice_chat.core.database import create_conversation, create_message

        conv = create_conversation(title="测试会话")

        message = create_message(
            conversation_id=conv.id,
            role="assistant",
            content="回复内容",
            audio_path="/audio/response.wav",
        )

        assert message.role == "assistant"
        assert message.content == "回复内容"
        assert message.audio_path == "/audio/response.wav"

    def test_get_messages_by_conversation(self):
        """测试：获取会话的所有消息"""
        from src.voice_chat.core.database import (
            create_conversation,
            create_message,
            get_messages_by_conversation,
        )

        conv = create_conversation(title="测试会话")

        # 创建多条消息
        msg1 = create_message(conv.id, "user", "问题1")
        msg2 = create_message(conv.id, "assistant", "回答1")
        msg3 = create_message(conv.id, "user", "问题2")

        messages = get_messages_by_conversation(conv.id)

        assert len(messages) == 3
        assert messages[0].id == msg1.id
        assert messages[1].id == msg2.id
        assert messages[2].id == msg3.id

    def test_get_messages_by_conversation_empty(self):
        """测试：获取空会话的消息"""
        from src.voice_chat.core.database import (
            create_conversation,
            get_messages_by_conversation,
        )

        conv = create_conversation(title="空会话")

        messages = get_messages_by_conversation(conv.id)

        assert len(messages) == 0

    def test_delete_messages_by_conversation(self):
        """测试：删除会话的所有消息"""
        from src.voice_chat.core.database import (
            create_conversation,
            create_message,
            delete_messages_by_conversation,
            get_messages_by_conversation,
        )

        conv = create_conversation(title="测试会话")

        # 创建消息
        create_message(conv.id, "user", "问题")
        create_message(conv.id, "assistant", "回答")

        # 删除消息
        count = delete_messages_by_conversation(conv.id)
        assert count == 2

        # 验证已删除
        messages = get_messages_by_conversation(conv.id)
        assert len(messages) == 0

    def test_cascade_delete_conversation_deletes_messages(self):
        """测试：删除会话应该级联删除关联消息"""
        from src.voice_chat.core.database import (
            create_conversation,
            create_message,
            delete_conversation,
            get_messages_by_conversation,
        )

        conv = create_conversation(title="测试会话")

        # 创建消息
        create_message(conv.id, "user", "问题")
        create_message(conv.id, "assistant", "回答")

        # 删除会话
        delete_conversation(conv.id)

        # 验证消息也被删除
        messages = get_messages_by_conversation(conv.id)
        assert len(messages) == 0

    def test_conversation_to_dict(self):
        """测试：Conversation to_dict 方法"""
        from src.voice_chat.core.database import create_conversation

        conv = create_conversation(title="测试", system_prompt="提示词")

        data = conv.to_dict()

        assert "id" in data
        assert "title" in data
        assert "system_prompt" in data
        assert "created_at" in data
        assert "updated_at" in data
        assert data["title"] == "测试"
        assert data["system_prompt"] == "提示词"

    def test_message_to_dict(self):
        """测试：Message to_dict 方法"""
        from src.voice_chat.core.database import create_conversation, create_message

        conv = create_conversation(title="测试")
        msg = create_message(conv.id, "user", "内容")

        data = msg.to_dict()

        assert "id" in data
        assert "conversation_id" in data
        assert "role" in data
        assert "content" in data
        assert "audio_path" in data
        assert "created_at" in data
        assert data["role"] == "user"
        assert data["content"] == "内容"

    def test_get_message(self):
        """测试：获取指定消息"""
        from src.voice_chat.core.database import create_conversation, create_message, get_message

        conv = create_conversation(title="测试")
        created = create_message(conv.id, "user", "测试消息")

        found = get_message(created.id)

        assert found is not None
        assert found.id == created.id
        assert found.content == "测试消息"

    def test_get_message_not_found(self):
        """测试：获取不存在的消息返回 None"""
        from src.voice_chat.core.database import get_message

        found = get_message("non-existent-id")
        assert found is None

    def test_conversation_message_relationship(self):
        """测试：Conversation 和 Message 的关联关系"""
        from src.voice_chat.core.database import create_conversation, create_message
        import uuid

        # 创建会话和消息
        conv = create_conversation(title="关联测试")
        create_message(conv.id, "user", "问题")
        create_message(conv.id, "assistant", "回答")

        # 使用会话重新获取并验证关联
        session = self.TestSessionLocal()
        try:
            fetched_conv = (
                session.query(Conversation)
                .filter(Conversation.id == conv.id)
                .first()
            )

            # 验证关联
            assert len(fetched_conv.messages) == 2
            assert fetched_conv.messages[0].role == "user"
            assert fetched_conv.messages[1].role == "assistant"
        finally:
            session.close()

    def test_create_message_with_invalid_role(self):
        """测试：创建消息时使用无效的 role 应该抛出 ValueError"""
        import pytest
        from src.voice_chat.core.database import create_conversation, create_message

        conv = create_conversation(title="测试会话")

        # 测试无效的 role 值
        with pytest.raises(ValueError, match="role 必须是 'user' 或 'assistant'"):
            create_message(conv.id, "invalid_role", "内容")

        with pytest.raises(ValueError, match="role 必须是 'user' 或 'assistant'"):
            create_message(conv.id, "system", "内容")

        with pytest.raises(ValueError, match="role 必须是 'user' 或 'assistant'"):
            create_message(conv.id, "", "内容")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
