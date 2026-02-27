"""场景保存 API 测试"""
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from src.voice_chat.main import app


@pytest.fixture
def client():
    """测试客户端"""
    return TestClient(app)


class TestSaveScenarioEndpoint:
    """POST /api/scenarios/save 端点测试"""

    def test_save_scenario_success(self, client):
        """测试成功保存场景（完整字段）"""
        from src.voice_chat.services.scenario import get_scenario_manager

        # 准备完整的场景数据
        scenario_data = {
            "scenario_id": "test-save-scenario-001",
            "title": "Test Save Scenario",
            "setting": "A test setting for save API",
            "npc_name": "Test NPC",
            "npc_role": "Test Role",
            "atmosphere": "Warm and cozy",
            "npc_personality": "Friendly and helpful",
            "npc_hidden_motive": "None",
            "npc_speech_style": "Casual",
            "npc_opening_line": "Hello there!",
            "player_role": "Customer",
            "player_background": "A test player",
            "player_constraints": ["Budget is $10"],
            "primary_goal": "Test the save API",
            "primary_success_criteria": "Scenario is saved correctly",
            "secondary_goals": [{"id": "sg1", "description": "Secondary goal"}],
            "hidden_goal": {"description": "Hidden objective"},
            "vocab_booster": [{"word": "test", "meaning": "A test word"}],
            "luna_briefing": "This is a test briefing",
            "luna_tips": ["Tip 1", "Tip 2"],
            "cultural_notes": ["Note 1"],
            "difficulty_tier": "beginner",
            "tags": ["test", "api"],
            "version": "1.0.0",
            "user_rating": 4.5,
            "play_count": 0
        }

        # 发送 POST 请求
        response = client.post("/api/scenarios/save", json=scenario_data)

        # 验证响应状态码
        assert response.status_code == 200

        # 验证响应内容
        data = response.json()
        assert data["success"] is True
        assert data["scenario_id"] == "test-save-scenario-001"

        # 验证场景已被保存到管理器
        manager = get_scenario_manager()
        saved_scenario = manager.get_scenario("test-save-scenario-001")
        assert saved_scenario is not None
        assert saved_scenario.title == "Test Save Scenario"
        assert saved_scenario.setting == "A test setting for save API"
        assert saved_scenario.npc_name == "Test NPC"
        assert saved_scenario.npc_role == "Test Role"

        # 清理测试场景
        manager.delete_scenario("test-save-scenario-001")

    def test_save_scenario_with_minimal_fields(self, client):
        """测试仅必填字段保存场景"""
        from src.voice_chat.services.scenario import get_scenario_manager

        # 只包含必填字段
        minimal_data = {
            "scenario_id": "test-minimal-scenario-001",
            "title": "Minimal Scenario",
            "setting": "A minimal setting",
            "npc_name": "Simple NPC",
            "npc_role": "Simple Role"
        }

        # 发送 POST 请求
        response = client.post("/api/scenarios/save", json=minimal_data)

        # 验证响应状态码
        assert response.status_code == 200

        # 验证响应内容
        data = response.json()
        assert data["success"] is True
        assert data["scenario_id"] == "test-minimal-scenario-001"

        # 验证场景已被保存，且可选字段有默认值
        manager = get_scenario_manager()
        saved_scenario = manager.get_scenario("test-minimal-scenario-001")
        assert saved_scenario is not None
        assert saved_scenario.title == "Minimal Scenario"
        # 验证可选字段有默认值
        assert saved_scenario.atmosphere == ""
        assert saved_scenario.npc_personality == ""
        assert saved_scenario.player_constraints == []
        assert saved_scenario.difficulty_tier == "intermediate"

        # 清理测试场景
        manager.delete_scenario("test-minimal-scenario-001")

    def test_save_scenario_already_exists(self, client):
        """测试保存已存在的场景（应该覆盖）"""
        from src.voice_chat.services.scenario import get_scenario_manager

        manager = get_scenario_manager()

        # 先创建一个场景
        original_scenario = manager.create_scenario(
            title="Original Title",
            setting="Original Setting",
            npc_name="Original NPC",
            npc_role="Original Role",
            player_role="Original Player",
            primary_goal="Original Goal"
        )
        original_id = original_scenario.scenario_id

        # 准备覆盖数据
        updated_data = {
            "scenario_id": original_id,
            "title": "Updated Title",
            "setting": "Updated Setting",
            "npc_name": "Updated NPC",
            "npc_role": "Updated Role"
        }

        # 发送 POST 请求
        response = client.post("/api/scenarios/save", json=updated_data)

        # 验证响应状态码
        assert response.status_code == 200

        # 验证响应内容
        data = response.json()
        assert data["success"] is True
        assert data["scenario_id"] == original_id

        # 验证场景已被更新（覆盖）
        saved_scenario = manager.get_scenario(original_id)
        assert saved_scenario is not None
        assert saved_scenario.title == "Updated Title"
        assert saved_scenario.setting == "Updated Setting"
        assert saved_scenario.npc_name == "Updated NPC"
        assert saved_scenario.npc_role == "Updated Role"

        # 清理测试场景
        manager.delete_scenario(original_id)

    def test_save_scenario_with_complex_fields(self, client):
        """测试保存包含复杂字段（列表、字典）的场景"""
        from src.voice_chat.services.scenario import get_scenario_manager

        # 包含复杂字段的场景数据
        complex_data = {
            "scenario_id": "test-complex-scenario-001",
            "title": "Complex Scenario",
            "setting": "A complex setting",
            "npc_name": "Complex NPC",
            "npc_role": "Complex Role",
            "player_constraints": ["Constraint 1", "Constraint 2", "Constraint 3"],
            "secondary_goals": [
                {"id": "goal1", "description": "First secondary goal"},
                {"id": "goal2", "description": "Second secondary goal"}
            ],
            "hidden_goal": {
                "description": "Secret objective",
                "trigger": "When player asks about X",
                "reward_text": "Bonus XP awarded!"
            },
            "vocab_booster": [
                {"word": "ubiquitous", "meaning": "Present everywhere", "example": "Smartphones are ubiquitous."},
                {"phrase": "piece of cake", "meaning": "Very easy", "example": "The test was a piece of cake."}
            ],
            "luna_tips": ["Listen carefully", "Ask questions", "Be polite"],
            "cultural_notes": ["Tip 15-20%", "Small talk is common"],
            "tags": ["complex", "test", "advanced"]
        }

        # 发送 POST 请求
        response = client.post("/api/scenarios/save", json=complex_data)

        # 验证响应状态码
        assert response.status_code == 200

        # 验证响应内容
        data = response.json()
        assert data["success"] is True
        assert data["scenario_id"] == "test-complex-scenario-001"

        # 验证复杂字段被正确保存
        manager = get_scenario_manager()
        saved_scenario = manager.get_scenario("test-complex-scenario-001")
        assert saved_scenario is not None
        assert len(saved_scenario.player_constraints) == 3
        assert saved_scenario.player_constraints[0] == "Constraint 1"
        assert len(saved_scenario.secondary_goals) == 2
        assert saved_scenario.secondary_goals[0]["id"] == "goal1"
        assert saved_scenario.hidden_goal is not None
        assert saved_scenario.hidden_goal["description"] == "Secret objective"
        assert len(saved_scenario.vocab_booster) == 2
        assert len(saved_scenario.luna_tips) == 3
        assert len(saved_scenario.cultural_notes) == 2
        assert len(saved_scenario.tags) == 3

        # 清理测试场景
        manager.delete_scenario("test-complex-scenario-001")

    def test_save_scenario_missing_required_field(self, client):
        """测试缺少必填字段时返回错误"""
        # 缺少 scenario_id（必填字段）
        incomplete_data = {
            "title": "Incomplete Scenario",
            "setting": "A setting",
            "npc_name": "NPC",
            "npc_role": "Role"
        }

        # 发送 POST 请求
        response = client.post("/api/scenarios/save", json=incomplete_data)

        # 验证返回 422 错误（验证失败）
        assert response.status_code == 422
