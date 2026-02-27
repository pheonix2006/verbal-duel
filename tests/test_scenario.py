"""场景模块测试"""
import pytest
from src.voice_chat.services.scenario import Scenario, ScenarioManager


def test_scenario_creation():
    """测试场景创建"""
    manager = ScenarioManager()
    scenario = manager.create_scenario(
        title="Test Scene",
        setting="A test setting",
        npc_name="Test NPC",
        npc_role="Test Role",
        player_role="Test Player",
        primary_goal="Test goal"
    )
    assert scenario.title == "Test Scene"
    assert scenario.scenario_id is not None


def test_scenario_to_dict():
    """测试场景序列化"""
    manager = ScenarioManager()
    scenario = manager.create_scenario(
        title="Test",
        setting="Setting",
        npc_name="NPC",
        npc_role="Role",
        player_role="Player",
        primary_goal="Goal"
    )
    data = scenario.to_dict()
    assert data["title"] == "Test"
    assert "scenario_id" in data


def test_get_scenario_by_id():
    """测试通过 ID 获取场景"""
    manager = ScenarioManager()
    created = manager.create_scenario(
        title="Find Me",
        setting="Setting",
        npc_name="NPC",
        npc_role="Role",
        player_role="Player",
        primary_goal="Goal"
    )
    found = manager.get_scenario(created.scenario_id)
    assert found is not None
    assert found.title == "Find Me"


def test_list_scenarios():
    """测试列出所有场景"""
    manager = ScenarioManager()
    manager.create_scenario(
        title="Scene 1",
        setting="S1",
        npc_name="N1",
        npc_role="R1",
        player_role="P1",
        primary_goal="G1"
    )
    manager.create_scenario(
        title="Scene 2",
        setting="S2",
        npc_name="N2",
        npc_role="R2",
        player_role="P2",
        primary_goal="G2"
    )
    scenarios = manager.list_scenarios()
    assert len(scenarios) >= 2
