"""测试 core/database.py"""

import pytest


def test_database_import():
    """测试数据库模块可以从新路径导入"""
    from src.voice_chat.core.database import init_db, get_session, Conversation, Message
    assert init_db is not None
    assert get_session is not None
    assert Conversation is not None
    assert Message is not None


def test_database_init():
    """测试数据库初始化"""
    from src.voice_chat.core.database import init_db
    # init_db 使用默认配置
    init_db()
    assert True  # 如果没有异常则通过
