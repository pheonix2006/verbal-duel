"""
Luna 助手测试模块

测试 Luna 数据模型和 API 端点
"""

import pytest
import json
import tempfile
import os
from pathlib import Path
from datetime import datetime

# 导入待测试的模块
from src.voice_chat.services.luna import (
    NotebookEntry,
    UserMistake,
    UserState,
    LunaManager,
    get_luna_manager,
    reset_luna_manager,
)


class TestNotebookEntry:
    """测试 NotebookEntry 数据类"""

    def test_create_notebook_entry(self):
        """测试创建黑话本条目"""
        entry = NotebookEntry(
            entry_id="test-001",
            phrase="I'm not being funny, but...",
            meaning="British way to soften a complaint",
            context="Used before expressing dissatisfaction",
            tags=["british", "daily", "softener"],
            created_at="2026-02-12T10:00:00"
        )

        assert entry.entry_id == "test-001"
        assert entry.phrase == "I'm not being funny, but..."
        assert entry.meaning == "British way to soften a complaint"
        assert entry.context == "Used before expressing dissatisfaction"
        assert entry.tags == ["british", "daily", "softener"]
        assert entry.created_at == "2026-02-12T10:00:00"

    def test_notebook_entry_to_dict(self):
        """测试 NotebookEntry 转换为字典"""
        entry = NotebookEntry(
            entry_id="test-002",
            phrase="It's a bit disappointing",
            meaning="British understatement for 'this is terrible'",
            context="Expressing strong dissatisfaction politely",
            tags=["british", "understatement"],
            created_at="2026-02-12T11:00:00"
        )

        result = entry.to_dict()

        assert isinstance(result, dict)
        assert result["entry_id"] == "test-002"
        assert result["phrase"] == "It's a bit disappointing"
        assert result["tags"] == ["british", "understatement"]

    def test_notebook_entry_from_dict(self):
        """测试从字典创建 NotebookEntry"""
        data = {
            "entry_id": "test-003",
            "phrase": "Cheers",
            "meaning": "Thank you / Goodbye",
            "context": "Casual British expression",
            "tags": ["british", "casual"],
            "created_at": "2026-02-12T12:00:00"
        }

        entry = NotebookEntry.from_dict(data)

        assert entry.entry_id == "test-003"
        assert entry.phrase == "Cheers"
        assert entry.tags == ["british", "casual"]


class TestUserMistake:
    """测试 UserMistake 数据类"""

    def test_create_user_mistake(self):
        """测试创建错题记录"""
        mistake = UserMistake(
            mistake_id="mistake-001",
            original="I want refund",
            correction="I would like a refund",
            scenario_context="Electronics store return scenario",
            timestamp="2026-02-12T10:30:00",
            resolved=False
        )

        assert mistake.mistake_id == "mistake-001"
        assert mistake.original == "I want refund"
        assert mistake.correction == "I would like a refund"
        assert mistake.scenario_context == "Electronics store return scenario"
        assert mistake.timestamp == "2026-02-12T10:30:00"
        assert mistake.resolved is False

    def test_user_mistake_to_dict(self):
        """测试 UserMistake 转换为字典"""
        mistake = UserMistake(
            mistake_id="mistake-002",
            original="You give me money back",
            correction="Could I please get a refund?",
            scenario_context="Store negotiation",
            timestamp="2026-02-12T11:30:00",
            resolved=True
        )

        result = mistake.to_dict()

        assert result["mistake_id"] == "mistake-002"
        assert result["resolved"] is True

    def test_user_mistake_from_dict(self):
        """测试从字典创建 UserMistake"""
        data = {
            "mistake_id": "mistake-003",
            "original": "I no understand",
            "correction": "I don't understand",
            "scenario_context": "General conversation",
            "timestamp": "2026-02-12T12:30:00",
            "resolved": False
        }

        mistake = UserMistake.from_dict(data)

        assert mistake.mistake_id == "mistake-003"
        assert mistake.original == "I no understand"


class TestUserState:
    """测试 UserState 数据类"""

    def test_create_default_user_state(self):
        """测试创建默认用户状态"""
        state = UserState()

        assert state.xp == 0
        assert state.level == 1
        assert state.total_conversations == 0
        assert state.streak_days == 0

    def test_create_user_state_with_values(self):
        """测试使用指定值创建用户状态"""
        state = UserState(
            xp=150,
            level=3,
            total_conversations=12,
            streak_days=5
        )

        assert state.xp == 150
        assert state.level == 3
        assert state.total_conversations == 12
        assert state.streak_days == 5

    def test_user_state_to_dict(self):
        """测试 UserState 转换为字典"""
        state = UserState(
            xp=200,
            level=4,
            total_conversations=15,
            streak_days=7
        )

        result = state.to_dict()

        assert result["xp"] == 200
        assert result["level"] == 4
        assert result["total_conversations"] == 15
        assert result["streak_days"] == 7

    def test_user_state_from_dict(self):
        """测试从字典创建 UserState"""
        data = {
            "xp": 300,
            "level": 5,
            "total_conversations": 20,
            "streak_days": 10
        }

        state = UserState.from_dict(data)

        assert state.xp == 300
        assert state.level == 5


class TestLunaManager:
    """测试 LunaManager 管理器"""

    @pytest.fixture
    def temp_storage(self, tmp_path):
        """创建临时存储路径"""
        return tmp_path / "luna.json"

    @pytest.fixture
    def manager(self, temp_storage):
        """创建使用临时存储的 LunaManager"""
        return LunaManager(storage_path=str(temp_storage))

    def test_create_luna_manager(self, manager):
        """测试创建 LunaManager"""
        assert manager is not None

    def test_get_default_user_state(self, manager):
        """测试获取默认用户状态"""
        state = manager.get_user_state()

        assert state is not None
        assert state.xp == 0
        assert state.level == 1

    def test_update_user_state(self, manager):
        """测试更新用户状态"""
        manager.update_user_state(xp=100, level=2)
        state = manager.get_user_state()

        assert state.xp == 100
        assert state.level == 2

    def test_add_notebook_entry(self, manager):
        """测试添加黑话本条目"""
        entry = manager.add_notebook_entry(
            phrase="break a leg",
            meaning="Good luck",
            context="Theater superstition, used before a performance",
            tags=["idiom", "theater"]
        )

        assert entry.entry_id is not None
        assert entry.phrase == "break a leg"
        assert "idiom" in entry.tags

    def test_get_notebook_entries(self, manager):
        """测试获取所有黑话本条目"""
        # 添加几个条目
        manager.add_notebook_entry(
            phrase="piece of cake",
            meaning="Very easy",
            context="Describing a simple task",
            tags=["idiom"]
        )
        manager.add_notebook_entry(
            phrase="hit the sack",
            meaning="Go to sleep",
            context="Informal expression",
            tags=["slang", "daily"]
        )

        entries = manager.get_notebook_entries()

        assert len(entries) == 2
        assert any(e.phrase == "piece of cake" for e in entries)
        assert any(e.phrase == "hit the sack" for e in entries)

    def test_add_mistake(self, manager):
        """测试添加错题记录"""
        mistake = manager.add_mistake(
            original="She don't know",
            correction="She doesn't know",
            scenario_context="Grammar practice"
        )

        assert mistake.mistake_id is not None
        assert mistake.original == "She don't know"
        assert mistake.correction == "She doesn't know"
        assert mistake.resolved is False

    def test_get_mistakes(self, manager):
        """测试获取所有错题记录"""
        manager.add_mistake(
            original="He go to school",
            correction="He goes to school",
            scenario_context="Grammar practice"
        )
        manager.add_mistake(
            original="I am agree",
            correction="I agree",
            scenario_context="Formal discussion"
        )

        mistakes = manager.get_mistakes()

        assert len(mistakes) == 2
        assert any(m.original == "He go to school" for m in mistakes)

    def test_resolve_mistake(self, manager):
        """测试解决错题"""
        mistake = manager.add_mistake(
            original="I have 20 years",
            correction="I am 20 years old",
            scenario_context="Self-introduction"
        )

        result = manager.resolve_mistake(mistake.mistake_id)

        assert result is True
        mistakes = manager.get_mistakes()
        resolved = next(m for m in mistakes if m.mistake_id == mistake.mistake_id)
        assert resolved.resolved is True

    def test_persistence(self, temp_storage):
        """测试数据持久化"""
        # 创建第一个管理器并添加数据
        manager1 = LunaManager(storage_path=str(temp_storage))
        manager1.add_notebook_entry(
            phrase="test phrase",
            meaning="test meaning",
            context="test context",
            tags=["test"]
        )
        manager1.update_user_state(xp=50, level=2)

        # 创建第二个管理器，验证数据持久化
        manager2 = LunaManager(storage_path=str(temp_storage))
        state = manager2.get_user_state()
        entries = manager2.get_notebook_entries()

        assert state.xp == 50
        assert state.level == 2
        assert len(entries) == 1
        assert entries[0].phrase == "test phrase"


class TestLunaManagerSingleton:
    """测试 LunaManager 单例模式"""

    def test_get_luna_manager_returns_same_instance(self):
        """测试 get_luna_manager 返回同一实例"""
        reset_luna_manager()  # 重置单例

        manager1 = get_luna_manager()
        manager2 = get_luna_manager()

        assert manager1 is manager2

    def test_reset_luna_manager(self):
        """测试重置单例"""
        reset_luna_manager()
        manager1 = get_luna_manager()

        reset_luna_manager()
        manager2 = get_luna_manager()

        # 重置后应该是不同实例（但可能共享同一存储文件）
        assert manager1 is not manager2


class TestLunaAPI:
    """测试 Luna API 端点（需要 FastAPI TestClient）"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        from fastapi.testclient import TestClient
        # 重置单例以确保测试隔离
        reset_luna_manager()
        from src.voice_chat.main import app
        return TestClient(app)

    def test_get_luna_state(self, client):
        """测试 GET /api/luna/state 端点"""
        response = client.get("/api/luna/state")

        assert response.status_code == 200
        data = response.json()
        assert "xp" in data
        assert "level" in data

    def test_get_notebook(self, client):
        """测试 GET /api/luna/notebook 端点"""
        response = client.get("/api/luna/notebook")

        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_add_notebook_entry(self, client):
        """测试 POST /api/luna/notebook 端点"""
        entry_data = {
            "phrase": "It's raining cats and dogs",
            "meaning": "Raining heavily",
            "context": "Weather description",
            "tags": ["idiom", "weather"]
        }

        response = client.post("/api/luna/notebook", json=entry_data)

        assert response.status_code == 200
        data = response.json()
        assert data["phrase"] == "It's raining cats and dogs"
        assert "entry_id" in data

    def test_luna_feedback(self, client):
        """测试 POST /api/luna/feedback 端点"""
        feedback_data = {
            "question": "How did I do in the last conversation?",
            "conversation_context": "I was ordering coffee at a cafe"
        }

        response = client.post("/api/luna/feedback", json=feedback_data)

        assert response.status_code == 200
        data = response.json()
        assert "response" in data
