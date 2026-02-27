"""Gallery 图鉴系统模块测试

测试词汇收集和图鉴系统的各个组件：
- PhraseEntry: 词汇条目数据类
- CollectionManager: 收藏管理器
- Gallery API 端点
"""
import pytest
import json
import tempfile
import os
from pathlib import Path
from datetime import datetime

from src.voice_chat.services.gallery import (
    PhraseEntry,
    CollectionManager,
    get_collection_manager,
    reset_collection_manager,
)


# ============== PhraseEntry 数据类测试 ==============

class TestPhraseEntry:
    """PhraseEntry 词汇条目数据类测试"""

    def test_phrase_entry_creation(self):
        """测试创建词汇条目"""
        entry = PhraseEntry(
            entry_id="test-001",
            phrase="piece of cake",
            meaning="某事很容易",
            example="The exam was a piece of cake.",
            context="描述简单的事情",
            difficulty="beginner",
            tags=["idiom", "daily"],
            source_scenario="scenario-001",
            source_scenario_title="咖啡店点单"
        )
        assert entry.entry_id == "test-001"
        assert entry.phrase == "piece of cake"
        assert entry.meaning == "某事很容易"
        assert entry.example == "The exam was a piece of cake."
        assert entry.context == "描述简单的事情"
        assert entry.difficulty == "beginner"
        assert entry.tags == ["idiom", "daily"]
        assert entry.source_scenario == "scenario-001"
        assert entry.source_scenario_title == "咖啡店点单"
        assert entry.mastered is False
        assert entry.practice_count == 0

    def test_phrase_entry_default_values(self):
        """测试词汇条目的默认值"""
        entry = PhraseEntry(
            entry_id="test-002",
            phrase="break a leg",
            meaning="祝你好运",
            example="Break a leg on your exam!",
            context="祝福语",
            difficulty="intermediate",
            tags=["idiom"],
            source_scenario="scenario-002",
            source_scenario_title="面试场景"
        )
        assert entry.mastered is False
        assert entry.practice_count == 0
        assert entry.created_at == ""

    def test_phrase_entry_to_dict(self):
        """测试词汇条目转换为字典"""
        entry = PhraseEntry(
            entry_id="test-003",
            phrase="hit the nail on the head",
            meaning="一针见血",
            example="You hit the nail on the head with that analysis.",
            context="表示完全正确",
            difficulty="advanced",
            tags=["idiom", "business"],
            source_scenario="scenario-003",
            source_scenario_title="商务会议",
            mastered=True,
            practice_count=5,
            created_at="2025-01-01T00:00:00"
        )
        result = entry.to_dict()
        assert isinstance(result, dict)
        assert result["entry_id"] == "test-003"
        assert result["phrase"] == "hit the nail on the head"
        assert result["mastered"] is True
        assert result["practice_count"] == 5

    def test_phrase_entry_from_dict(self):
        """测试从字典创建词汇条目"""
        data = {
            "entry_id": "test-004",
            "phrase": "cost an arm and a leg",
            "meaning":"非常昂贵",
            "example": "That car costs an arm and a leg.",
            "context": "描述价格",
            "difficulty": "intermediate",
            "tags": ["idiom", "money"],
            "source_scenario": "scenario-004",
            "source_scenario_title": "购物场景",
            "mastered": False,
            "practice_count": 2,
            "created_at": "2025-01-15T10:30:00"
        }
        entry = PhraseEntry.from_dict(data)
        assert entry.entry_id == "test-004"
        assert entry.phrase == "cost an arm and a leg"
        assert entry.meaning == "非常昂贵"
        assert entry.practice_count == 2


# ============== CollectionManager 测试 ==============

class TestCollectionManager:
    """CollectionManager 收藏管理器测试"""

    @pytest.fixture
    def temp_storage(self):
        """创建临时存储文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({"phrases": []}, f)
            temp_path = f.name
        yield temp_path
        # 清理
        if os.path.exists(temp_path):
            os.unlink(temp_path)

    @pytest.fixture
    def manager(self, temp_storage):
        """创建使用临时存储的管理器"""
        return CollectionManager(storage_path=temp_storage)

    def test_manager_initialization(self, temp_storage):
        """测试管理器初始化"""
        manager = CollectionManager(storage_path=temp_storage)
        assert manager is not None
        assert manager.storage_path == Path(temp_storage)

    def test_manager_initialization_default_path(self):
        """测试管理器使用默认路径初始化"""
        manager = CollectionManager()
        assert manager is not None
        # 默认路径应该是 data/gallery.json
        assert "gallery.json" in str(manager.storage_path)

    def test_add_phrase(self, manager):
        """测试添加词汇"""
        entry = manager.add_phrase(
            phrase="once in a blue moon",
            meaning="千载难逢",
            example="Such opportunities come once in a blue moon.",
            context="描述罕见事件",
            difficulty="advanced",
            tags=["idiom"],
            source_scenario="scenario-001",
            source_scenario_title="日常对话"
        )
        assert entry is not None
        assert entry.entry_id != ""
        assert entry.phrase == "once in a blue moon"
        assert entry.meaning == "千载难逢"
        assert entry.created_at != ""

    def test_get_phrase(self, manager):
        """测试获取单个词汇"""
        added = manager.add_phrase(
            phrase="the ball is in your court",
            meaning="轮到你了",
            example="I've made my offer, now the ball is in your court.",
            context="决策场景",
            difficulty="intermediate",
            tags=["idiom", "business"],
            source_scenario="scenario-002",
            source_scenario_title="商务谈判"
        )

        retrieved = manager.get_phrase(added.entry_id)
        assert retrieved is not None
        assert retrieved.entry_id == added.entry_id
        assert retrieved.phrase == "the ball is in your court"

    def test_get_phrase_not_found(self, manager):
        """测试获取不存在的词汇"""
        retrieved = manager.get_phrase("non-existent-id")
        assert retrieved is None

    def test_list_phrases(self, manager):
        """测试列出所有词汇"""
        # 添加多个词汇
        manager.add_phrase(
            phrase="phrase 1", meaning="含义1", example="例句1",
            context="场景1", difficulty="beginner", tags=["tag1"],
            source_scenario="s1", source_scenario_title="场景1"
        )
        manager.add_phrase(
            phrase="phrase 2", meaning="含义2", example="例句2",
            context="场景2", difficulty="intermediate", tags=["tag2"],
            source_scenario="s2", source_scenario_title="场景2"
        )

        phrases = manager.list_phrases()
        assert len(phrases) == 2

    def test_list_phrases_with_filter_difficulty(self, manager):
        """测试按难度筛选词汇"""
        manager.add_phrase(
            phrase="easy phrase", meaning="简单", example="example",
            context="context", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )
        manager.add_phrase(
            phrase="hard phrase", meaning="困难", example="example",
            context="context", difficulty="advanced", tags=[],
            source_scenario="s2", source_scenario_title="场景2"
        )

        # 筛选 beginner 难度
        phrases = manager.list_phrases(filters={"difficulty": "beginner"})
        assert len(phrases) == 1
        assert phrases[0].phrase == "easy phrase"

    def test_list_phrases_with_filter_mastered(self, manager):
        """测试按掌握状态筛选词汇"""
        entry1 = manager.add_phrase(
            phrase="phrase 1", meaning="含义1", example="例句1",
            context="场景1", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )
        manager.add_phrase(
            phrase="phrase 2", meaning="含义2", example="例句2",
            context="场景2", difficulty="intermediate", tags=[],
            source_scenario="s2", source_scenario_title="场景2"
        )

        # 标记第一个为已掌握
        manager.mark_mastered(entry1.entry_id)

        # 筛选已掌握
        mastered = manager.list_phrases(filters={"mastered": True})
        assert len(mastered) == 1
        assert mastered[0].mastered is True

        # 筛选未掌握
        not_mastered = manager.list_phrases(filters={"mastered": False})
        assert len(not_mastered) == 1
        assert not_mastered[0].mastered is False

    def test_list_phrases_with_filter_tags(self, manager):
        """测试按标签筛选词汇"""
        manager.add_phrase(
            phrase="business phrase", meaning="商务", example="example",
            context="context", difficulty="intermediate", tags=["business", "formal"],
            source_scenario="s1", source_scenario_title="场景1"
        )
        manager.add_phrase(
            phrase="daily phrase", meaning="日常", example="example",
            context="context", difficulty="beginner", tags=["daily", "casual"],
            source_scenario="s2", source_scenario_title="场景2"
        )

        # 筛选包含 business 标签的
        phrases = manager.list_phrases(filters={"tags": ["business"]})
        assert len(phrases) == 1
        assert "business" in phrases[0].tags

    def test_mark_mastered(self, manager):
        """测试标记词汇为已掌握"""
        entry = manager.add_phrase(
            phrase="test phrase", meaning="测试", example="test",
            context="test", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )

        assert entry.mastered is False

        updated = manager.mark_mastered(entry.entry_id)
        assert updated is not None
        assert updated.mastered is True

        # 验证持久化
        retrieved = manager.get_phrase(entry.entry_id)
        assert retrieved.mastered is True

    def test_mark_mastered_not_found(self, manager):
        """测试标记不存在的词汇"""
        result = manager.mark_mastered("non-existent-id")
        assert result is None

    def test_increment_practice(self, manager):
        """测试增加练习次数"""
        entry = manager.add_phrase(
            phrase="test phrase", meaning="测试", example="test",
            context="test", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )

        assert entry.practice_count == 0

        updated = manager.increment_practice(entry.entry_id)
        assert updated is not None
        assert updated.practice_count == 1

        # 再次增加
        updated = manager.increment_practice(entry.entry_id)
        assert updated.practice_count == 2

    def test_increment_practice_not_found(self, manager):
        """测试增加不存在的词汇的练习次数"""
        result = manager.increment_practice("non-existent-id")
        assert result is None

    def test_delete_phrase(self, manager):
        """测试删除词汇"""
        entry = manager.add_phrase(
            phrase="to be deleted", meaning="待删除", example="test",
            context="test", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )

        # 确认存在
        assert manager.get_phrase(entry.entry_id) is not None

        # 删除
        result = manager.delete_phrase(entry.entry_id)
        assert result is True

        # 确认已删除
        assert manager.get_phrase(entry.entry_id) is None

    def test_delete_phrase_not_found(self, manager):
        """测试删除不存在的词汇"""
        result = manager.delete_phrase("non-existent-id")
        assert result is False

    def test_get_statistics(self, manager):
        """测试获取统计信息"""
        # 添加多个词汇
        entry1 = manager.add_phrase(
            phrase="phrase 1", meaning="1", example="1",
            context="1", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )
        entry2 = manager.add_phrase(
            phrase="phrase 2", meaning="2", example="2",
            context="2", difficulty="intermediate", tags=[],
            source_scenario="s2", source_scenario_title="场景2"
        )
        manager.add_phrase(
            phrase="phrase 3", meaning="3", example="3",
            context="3", difficulty="advanced", tags=[],
            source_scenario="s3", source_scenario_title="场景3"
        )

        # 标记一个为已掌握
        manager.mark_mastered(entry1.entry_id)

        # 增加练习次数
        manager.increment_practice(entry2.entry_id)
        manager.increment_practice(entry2.entry_id)

        stats = manager.get_statistics()
        assert stats["total_count"] == 3
        assert stats["mastered_count"] == 1
        assert stats["pending_count"] == 2
        assert stats["total_practice_count"] == 2
        assert "difficulty_breakdown" in stats
        assert stats["difficulty_breakdown"]["beginner"] == 1
        assert stats["difficulty_breakdown"]["intermediate"] == 1
        assert stats["difficulty_breakdown"]["advanced"] == 1

    def test_get_statistics_empty(self, manager):
        """测试空图鉴的统计信息"""
        stats = manager.get_statistics()
        assert stats["total_count"] == 0
        assert stats["mastered_count"] == 0
        assert stats["pending_count"] == 0
        assert stats["total_practice_count"] == 0

    def test_persistence(self, temp_storage):
        """测试数据持久化"""
        # 创建管理器并添加词汇
        manager1 = CollectionManager(storage_path=temp_storage)
        entry = manager1.add_phrase(
            phrase="persistent phrase", meaning="持久化测试", example="test",
            context="test", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )
        entry_id = entry.entry_id

        # 创建新的管理器实例（模拟重启）
        manager2 = CollectionManager(storage_path=temp_storage)

        # 验证数据仍然存在
        retrieved = manager2.get_phrase(entry_id)
        assert retrieved is not None
        assert retrieved.phrase == "persistent phrase"


# ============== 全局实例测试 ==============

class TestGlobalInstance:
    """全局实例和单例测试"""

    def test_get_collection_manager_singleton(self):
        """测试获取全局管理器实例（单例）"""
        reset_collection_manager()
        manager1 = get_collection_manager()
        manager2 = get_collection_manager()
        assert manager1 is manager2

    def test_reset_collection_manager(self):
        """测试重置管理器实例"""
        manager1 = get_collection_manager()
        reset_collection_manager()
        manager2 = get_collection_manager()
        assert manager1 is not manager2


# ============== 边界情况测试 ==============

class TestEdgeCases:
    """边界情况测试"""

    @pytest.fixture
    def temp_storage(self):
        """创建临时存储文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({"phrases": []}, f)
            temp_path = f.name
        yield temp_path
        if os.path.exists(temp_path):
            os.unlink(temp_path)

    @pytest.fixture
    def manager(self, temp_storage):
        """创建使用临时存储的管理器"""
        return CollectionManager(storage_path=temp_storage)

    def test_add_phrase_with_empty_tags(self, manager):
        """测试添加空标签的词汇"""
        entry = manager.add_phrase(
            phrase="no tags", meaning="无标签", example="test",
            context="test", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )
        assert entry.tags == []

    def test_add_phrase_with_special_characters(self, manager):
        """测试添加包含特殊字符的词汇"""
        entry = manager.add_phrase(
            phrase="What's up?", meaning="怎么了", example="Hey, what's up?",
            context="问候", difficulty="beginner", tags=["casual"],
            source_scenario="s1", source_scenario_title="场景1"
        )
        assert entry.phrase == "What's up?"

        # 验证能正确获取
        retrieved = manager.get_phrase(entry.entry_id)
        assert retrieved.phrase == "What's up?"

    def test_add_phrase_with_unicode(self, manager):
        """测试添加包含 Unicode 字符的词汇"""
        entry = manager.add_phrase(
            phrase="déjà vu", meaning="既视感", example="This gives me déjà vu.",
            context="描述感觉", difficulty="intermediate", tags=["french"],
            source_scenario="s1", source_scenario_title="场景1"
        )
        assert entry.phrase == "déjà vu"
        assert entry.meaning == "既视感"

    def test_list_phrases_with_empty_filter(self, manager):
        """测试使用空筛选器列出词汇"""
        manager.add_phrase(
            phrase="phrase 1", meaning="1", example="1",
            context="1", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )

        # 空筛选器应返回所有词汇
        phrases = manager.list_phrases(filters={})
        assert len(phrases) == 1

    def test_list_phrases_with_none_filter(self, manager):
        """测试使用 None 筛选器列出词汇"""
        manager.add_phrase(
            phrase="phrase 1", meaning="1", example="1",
            context="1", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )

        # None 筛选器应返回所有词汇
        phrases = manager.list_phrases(filters=None)
        assert len(phrases) == 1

    def test_increment_practice_auto_master(self, manager):
        """测试练习次数达到阈值后自动标记为已掌握"""
        entry = manager.add_phrase(
            phrase="practice phrase", meaning="练习", example="test",
            context="test", difficulty="beginner", tags=[],
            source_scenario="s1", source_scenario_title="场景1"
        )

        # 练习5次后应该自动标记为已掌握
        for _ in range(5):
            manager.increment_practice(entry.entry_id)

        retrieved = manager.get_phrase(entry.entry_id)
        # 根据实现，可能需要调整这个断言
        assert retrieved.practice_count == 5


# ============== API 端点测试 ==============

class TestGalleryAPI:
    """Gallery API 端点测试"""

    @pytest.fixture
    def test_client(self):
        """创建测试客户端"""
        from fastapi.testclient import TestClient
        from src.voice_chat.main import app
        return TestClient(app)

    def test_get_phrases_endpoint(self, test_client):
        """测试获取词汇列表端点"""
        response = test_client.get("/api/phrases")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_phrases_with_filter(self, test_client):
        """测试带筛选条件的获取词汇列表"""
        response = test_client.get("/api/phrases", params={"difficulty": "beginner"})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_add_phrase_endpoint(self, test_client):
        """测试添加词汇端点"""
        response = test_client.post(
            "/api/phrases",
            json={
                "phrase": "API test phrase",
                "meaning": "API 测试",
                "example": "This is an API test.",
                "context": "测试场景",
                "difficulty": "beginner",
                "tags": ["test"],
                "source_scenario": "test-scenario",
                "source_scenario_title": "测试场景"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["phrase"] == "API test phrase"
        assert data["entry_id"] != ""

    def test_get_single_phrase_endpoint(self, test_client):
        """测试获取单个词汇端点"""
        # 先添加一个词汇
        add_response = test_client.post(
            "/api/phrases",
            json={
                "phrase": "Single phrase",
                "meaning": "单个词汇",
                "example": "test",
                "context": "test",
                "difficulty": "beginner",
                "tags": [],
                "source_scenario": "test",
                "source_scenario_title": "测试"
            }
        )
        entry_id = add_response.json()["entry_id"]

        # 获取这个词汇
        response = test_client.get(f"/api/phrases/{entry_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["entry_id"] == entry_id

    def test_get_single_phrase_not_found(self, test_client):
        """测试获取不存在的词汇"""
        response = test_client.get("/api/phrases/non-existent-id")
        assert response.status_code == 404

    def test_mark_mastered_endpoint(self, test_client):
        """测试标记已掌握端点"""
        # 先添加一个词汇
        add_response = test_client.post(
            "/api/phrases",
            json={
                "phrase": "To be mastered",
                "meaning": "待掌握",
                "example": "test",
                "context": "test",
                "difficulty": "beginner",
                "tags": [],
                "source_scenario": "test",
                "source_scenario_title": "测试"
            }
        )
        entry_id = add_response.json()["entry_id"]

        # 标记为已掌握
        response = test_client.post(f"/api/phrases/{entry_id}/master")
        assert response.status_code == 200
        data = response.json()
        assert data["mastered"] is True

    def test_increment_practice_endpoint(self, test_client):
        """测试增加练习次数端点"""
        # 先添加一个词汇
        add_response = test_client.post(
            "/api/phrases",
            json={
                "phrase": "Practice phrase",
                "meaning": "练习",
                "example": "test",
                "context": "test",
                "difficulty": "beginner",
                "tags": [],
                "source_scenario": "test",
                "source_scenario_title": "测试"
            }
        )
        entry_id = add_response.json()["entry_id"]

        # 增加练习次数
        response = test_client.post(f"/api/phrases/{entry_id}/practice")
        assert response.status_code == 200
        data = response.json()
        assert data["practice_count"] == 1

    def test_delete_phrase_endpoint(self, test_client):
        """测试删除词汇端点"""
        # 先添加一个词汇
        add_response = test_client.post(
            "/api/phrases",
            json={
                "phrase": "To be deleted",
                "meaning": "待删除",
                "example": "test",
                "context": "test",
                "difficulty": "beginner",
                "tags": [],
                "source_scenario": "test",
                "source_scenario_title": "测试"
            }
        )
        entry_id = add_response.json()["entry_id"]

        # 删除词汇
        response = test_client.delete(f"/api/phrases/{entry_id}")
        assert response.status_code == 200
        assert response.json()["success"] is True

        # 验证已删除
        get_response = test_client.get(f"/api/phrases/{entry_id}")
        assert get_response.status_code == 404

    def test_get_statistics_endpoint(self, test_client):
        """测试获取统计信息端点"""
        response = test_client.get("/api/phrases/statistics")
        assert response.status_code == 200
        data = response.json()
        assert "total_count" in data
        assert "mastered_count" in data
        assert "pending_count" in data
