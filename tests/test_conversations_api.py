"""
会话管理 API 测试
测试多会话相关的所有端点

注意：由于 FastAPI 和 SQLAlchemy 的初始化复杂性，
这些测试使用真实的临时数据库文件而不是内存数据库。
"""

import base64
import os
import sys
import tempfile
import shutil

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient

from src.voice_chat.core import database
from src.voice_chat.core.database import Base, create_conversation, create_message
from src.voice_chat.services.chat import reset_chat_manager

# 创建临时数据库目录
from pathlib import Path
TEMP_DB_DIR = Path(tempfile.mkdtemp())
TEMP_DB_PATH = TEMP_DB_DIR / "test_voice_chat.db"
TEMP_AUDIO_DIR = TEMP_DB_DIR / "audio"
TEMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)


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
    import src.voice_chat.main as main
    importlib.reload(main)

    yield main.app

    # 清理：删除临时文件
    try:
        if os.path.exists(TEMP_DB_PATH):
            os.remove(TEMP_DB_PATH)
    except:
        pass


class TestConversationsAPI:
    """测试会话管理 API"""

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

    def test_create_conversation(self):
        """测试：创建新会话"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        response = client.post(
            "/conversations",
            json={
                "title": "测试会话",
                "system_prompt": "你是一个助手"
            }
        )

        if response.status_code != 200:
            print(f"Error response: {response.text}")
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["title"] == "测试会话"
        assert data["system_prompt"] == "你是一个助手"
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_conversation_without_optional_fields(self):
        """测试：创建会话时不提供可选字段"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        response = client.post("/conversations", json={})

        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["title"] is None
        assert data["system_prompt"] is None

    def test_create_conversation_sets_current(self):
        """测试：创建会话后自动设置为当前会话"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        response = client.post(
            "/conversations",
            json={"title": "新会话"}
        )

        assert response.status_code == 200
        conv_id = response.json()["id"]

        # 获取当前会话
        current_response = client.get("/conversations/current")
        assert current_response.status_code == 200
        current_data = current_response.json()
        assert current_data["conversation_id"] == conv_id

    def test_get_conversations(self):
        """测试：获取所有会话列表"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建多个会话
        conv1 = client.post("/conversations", json={"title": "会话1"}).json()
        conv2 = client.post("/conversations", json={"title": "会话2"}).json()

        response = client.get("/conversations")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2

        titles = [c["title"] for c in data]
        assert "会话1" in titles
        assert "会话2" in titles

    def test_get_conversations_ordering(self):
        """测试：会话列表按更新时间倒序"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建会话
        conv1 = client.post("/conversations", json={"title": "第一个"}).json()

        # 更新第二个会话（通过操作让它变成最新的）
        conv2 = client.post("/conversations", json={"title": "第二个"}).json()

        response = client.get("/conversations")
        data = response.json()

        # 最新的应该在前面
        assert data[0]["id"] == conv2["id"]

    def test_get_conversation_detail(self):
        """测试：获取会话详情"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建会话
        conv_response = client.post(
            "/conversations",
            json={"title": "详情测试"}
        )
        conv_id = conv_response.json()["id"]

        # 添加一些消息
        create_message(conv_id, "user", "你好")
        create_message(conv_id, "assistant", "你好！")

        # 获取详情
        response = client.get(f"/conversations/{conv_id}")

        assert response.status_code == 200
        data = response.json()
        assert "conversation" in data
        assert "messages" in data
        assert data["conversation"]["id"] == conv_id
        assert len(data["messages"]) == 2

    def test_get_conversation_detail_not_found(self):
        """测试：获取不存在的会话返回 404"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        response = client.get("/conversations/non-existent-id")

        assert response.status_code == 404
        assert "会话不存在" in response.json()["detail"]

    def test_update_conversation_title(self):
        """测试：更新会话标题"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建会话
        conv_response = client.post(
            "/conversations",
            json={"title": "原标题"}
        )
        conv_id = conv_response.json()["id"]

        # 更新标题
        response = client.put(
            f"/conversations/{conv_id}",
            json={"title": "新标题"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "新标题"

    def test_update_conversation_not_found(self):
        """测试：更新不存在的会话返回 404"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        response = client.put(
            "/conversations/non-existent-id",
            json={"title": "新标题"}
        )

        assert response.status_code == 404

    def test_delete_conversation(self):
        """测试：删除会话"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建会话
        conv_response = client.post(
            "/conversations",
            json={"title": "待删除"}
        )
        conv_id = conv_response.json()["id"]

        # 删除
        response = client.delete(f"/conversations/{conv_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

        # 验证已删除
        get_response = client.get(f"/conversations/{conv_id}")
        assert get_response.status_code == 404

    def test_delete_conversation_not_found(self):
        """测试：删除不存在的会话返回 404"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        response = client.delete("/conversations/non-existent-id")

        assert response.status_code == 404

    def test_switch_conversation(self):
        """测试：切换当前会话"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建两个会话
        conv1 = client.post("/conversations", json={"title": "会话1"}).json()
        conv2 = client.post("/conversations", json={"title": "会话2"}).json()

        # 切换到第一个会话
        response = client.post(f"/conversations/{conv1['id']}/switch")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["conversation_id"] == conv1["id"]

        # 验证当前会话
        current_response = client.get("/conversations/current")
        assert current_response.json()["conversation_id"] == conv1["id"]

    def test_switch_conversation_not_found(self):
        """测试：切换到不存在的会话返回 404"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        response = client.post("/conversations/non-existent-id/switch")

        assert response.status_code == 404

    def test_get_current_conversation(self):
        """测试：获取当前会话"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建会话
        conv_response = client.post(
            "/conversations",
            json={"title": "当前会话"}
        )
        conv_id = conv_response.json()["id"]

        # 获取当前会话
        response = client.get("/conversations/current")

        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == conv_id
        assert data["conversation"]["title"] == "当前会话"

    def test_get_current_conversation_when_none(self):
        """测试：没有当前会话时的响应"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 先切换到一个会话
        conv = client.post("/conversations", json={}).json()
        client.post(f"/conversations/{conv['id']}/switch")

        # 删除该会话
        client.delete(f"/conversations/{conv['id']}")

        # 获取当前会话（应该返回 null）
        response = client.get("/conversations/current")

        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] is None

    def test_chat_with_conversation_id(self):
        """测试：使用指定会话 ID 进行聊天"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建会话
        conv_response = client.post(
            "/conversations",
            json={"title": "聊天测试"}
        )
        conv_id = conv_response.json()["id"]

        # 模拟音频数据
        audio_data = base64.b64encode(
            b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
        ).decode("utf-8")

        # 发送聊天请求（带会话 ID）
        response = client.post(
            "/chat",
            json={
                "audio": audio_data,
                "format": "wav",
                "conversation_id": conv_id
            }
        )

        # 应该返回响应（即使有错误也是有效的请求）
        assert response.status_code == 200
        data = response.json()
        assert "audio" in data or "error" in data

    def test_history_with_conversation_id(self):
        """测试：获取指定会话的历史记录"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建会话并添加消息
        conv_response = client.post(
            "/conversations",
            json={"title": "历史测试"}
        )
        conv_id = conv_response.json()["id"]

        create_message(conv_id, "user", "消息1")
        create_message(conv_id, "assistant", "回复1")

        # 获取历史
        response = client.get(f"/history?conversation_id={conv_id}")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["content"] == "消息1"
        assert data[1]["content"] == "回复1"

    def test_clear_history_uses_current_conversation(self):
        """测试：清空历史使用当前会话"""
        from fastapi.testclient import TestClient
        import src.voice_chat.main as main
        client = TestClient(main.app)

        # 创建会话
        conv_response = client.post(
            "/conversations",
            json={"title": "清空测试"}
        )
        conv_id = conv_response.json()["id"]

        create_message(conv_id, "user", "测试消息")

        # 清空历史
        client.post("/clear")

        # 验证消息已清空
        response = client.get(f"/conversations/{conv_id}")
        assert response.status_code == 200
        assert len(response.json()["messages"]) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
