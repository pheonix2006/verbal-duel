"""Gallery 图鉴系统集成测试

测试 Shadow Evaluator 与 Gallery 的自动收集功能
"""
import pytest
import tempfile
import os
from unittest.mock import patch

from src.voice_chat.services.shadow_evaluator import ShadowEvaluator, reset_shadow_evaluator
from src.voice_chat.services.gallery import CollectionManager, reset_collection_manager


class TestGalleryAutoCollection:
    """图鉴自动收集功能测试"""

    @pytest.fixture
    def temp_storage(self):
        """创建临时存储文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write('{"phrases": []}')
            temp_path = f.name
        yield temp_path
        if os.path.exists(temp_path):
            os.unlink(temp_path)

    @pytest.fixture
    def manager(self, temp_storage):
        """创建使用临时存储的管理器"""
        return CollectionManager(storage_path=temp_storage)

    @pytest.fixture
    def evaluator(self, temp_storage):
        """创建 Shadow Evaluator"""
        reset_shadow_evaluator()
        return ShadowEvaluator()

    def test_auto_collect_native_expressions(self, manager, evaluator, temp_storage):
        """测试自动收集地道表达"""
        # 模拟场景数据
        scenario = {
            "scenario_id": "test-scenario-001",
            "title": "咖啡店场景",
            "setting": "在一家咖啡馆里"
        }

        # 模拟检测到的地道表达
        native_expressions = ["piece of cake", "break a leg"]

        # 使用 mock 来替换全局 manager
        with patch('src.voice_chat.services.gallery.get_collection_manager', return_value=manager):
            # 调用自动收集
            evaluator._collect_native_expressions(native_expressions, scenario)

        # 验证词汇被添加
        phrases = manager.list_phrases()
        assert len(phrases) == 2  # 精确匹配

        # 验证添加的表达正确
        added_phrases = [p for p in phrases if p.phrase in native_expressions]
        assert len(added_phrases) == 2

        # 验证来源信息
        for phrase in added_phrases:
            assert phrase.source_scenario == "test-scenario-001"
            assert "咖啡店" in phrase.source_scenario_title or "咖啡馆" in phrase.source_scenario_title

    def test_auto_collect_avoids_duplicates(self, manager, evaluator):
        """测试自动收集避免重复"""
        # 先手动添加一个表达
        manager.add_phrase(
            phrase="piece of cake",
            meaning="很容易",
            example="It was a piece of cake.",
            context="描述简单任务",
            difficulty="beginner",
            tags=["idiom"],
            source_scenario="manual",
            source_scenario_title="手动添加"
        )

        scenario = {
            "scenario_id": "test-scenario-002",
            "title": "测试场景"
        }

        # 使用 mock 来替换全局 manager
        with patch('src.voice_chat.services.gallery.get_collection_manager', return_value=manager):
            # 尝试自动收集已存在的表达
            evaluator._collect_native_expressions(["piece of cake"], scenario)

        # 验证没有重复添加
        phrases = manager.list_phrases()
        piece_of_cake_phrases = [p for p in phrases if p.phrase == "piece of cake"]
        assert len(piece_of_cake_phrases) == 1

    def test_empty_native_expressions(self, manager, evaluator):
        """测试空表达列表不报错"""
        scenario = {"scenario_id": "test", "title": "测试"}

        # 使用 mock 来替换全局 manager
        with patch('src.voice_chat.services.gallery.get_collection_manager', return_value=manager):
            # 不应该抛出异常
            evaluator._collect_native_expressions([], scenario)

        # 验证没有添加词汇
        phrases = manager.list_phrases()
        assert len(phrases) == 0
