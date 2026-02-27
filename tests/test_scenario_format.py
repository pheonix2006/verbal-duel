"""测试 secondary_goals 格式规范化函数"""

import pytest
from src.voice_chat.services.scenario import normalize_secondary_goals


class TestNormalizeSecondaryGoals:
    """测试 normalize_secondary_goals 函数"""

    def test_normalize_dict_format(self):
        """字典格式转换为列表格式"""
        # 旧格式：字典
        input_data = {
            "polite": "使用礼貌用语进行对话",
            "clarification": "主动询问不清楚的地方"
        }

        result = normalize_secondary_goals(input_data)

        # 应该转换为列表格式
        assert isinstance(result, list)
        assert len(result) == 2

        # 验证转换后的结构
        ids = [item["id"] for item in result]
        assert "polite" in ids
        assert "clarification" in ids

        # 验证描述正确
        for item in result:
            if item["id"] == "polite":
                assert item["description"] == "使用礼貌用语进行对话"
            elif item["id"] == "clarification":
                assert item["description"] == "主动询问不清楚的地方"

    def test_normalize_list_format_unchanged(self):
        """列表格式保持不变"""
        # 新格式：已经是列表
        input_data = [
            {"id": "polite", "description": "使用礼貌用语进行对话"},
            {"id": "clarification", "description": "主动询问不清楚的地方"}
        ]

        result = normalize_secondary_goals(input_data)

        # 应该保持列表格式
        assert isinstance(result, list)
        assert len(result) == 2
        assert result == input_data

    def test_normalize_empty_list(self):
        """空列表"""
        result = normalize_secondary_goals([])
        assert result == []

    def test_normalize_empty_dict(self):
        """空字典"""
        result = normalize_secondary_goals({})
        assert result == []

    def test_normalize_none(self):
        """None 值"""
        result = normalize_secondary_goals(None)
        assert result == []

    def test_normalize_list_with_missing_fields(self):
        """列表中缺少字段的项"""
        # 有些项可能缺少 id 或 description 字段
        input_data = [
            {"id": "polite", "description": "使用礼貌用语进行对话"},
            {"id": "clarification"},  # 缺少 description
            {"description": "只有描述"},  # 缺少 id
            {}  # 空字典
        ]

        result = normalize_secondary_goals(input_data)

        # 应该返回有效项，并为缺失字段提供默认值
        assert isinstance(result, list)
        assert len(result) == 4

        # 验证每个项都有 id 和 description 字段
        for item in result:
            assert "id" in item
            assert "description" in item

        # 验证有效项保持原值
        assert result[0]["id"] == "polite"
        assert result[0]["description"] == "使用礼貌用语进行对话"

    def test_normalize_single_item_dict(self):
        """单个项目的字典"""
        input_data = {"single_goal": "单个目标描述"}
        result = normalize_secondary_goals(input_data)

        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["id"] == "single_goal"
        assert result[0]["description"] == "单个目标描述"
