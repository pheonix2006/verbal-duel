"""场景生成器测试"""
import pytest
from unittest.mock import Mock, patch
from src.voice_chat.services.scenario import ScenarioGenerator, Scenario


def test_generator_initialization():
    """测试生成器初始化"""
    generator = ScenarioGenerator(api_key="test-key")
    assert generator is not None


def test_generator_with_scenario_model():
    """测试生成器使用指定的场景生成模型"""
    generator = ScenarioGenerator(
        api_key="test-key",
        scenario_model="minimax/minimax-m2-5.5"
    )
    assert generator.scenario_model == "minimax/minimax-m2-5.5"


def test_generate_scenario_structure():
    """测试生成场景的结构"""
    generator = ScenarioGenerator(api_key="test-key")

    # Mock LLM response
    with patch.object(generator, '_call_llm') as mock_llm:
        mock_llm.return_value = {
            "title": "Coffee Shop Encounter",
            "setting": "A busy coffee shop in Seattle",
            "npc_name": "Sarah",
            "npc_role": "Barista",
            "npc_personality": "Friendly but busy",
            "npc_hidden_motive": "Trying to finish her shift on time",
            "npc_speech_style": "Casual American English",
            "npc_opening_line": "Hi there! What can I get for you today?",
            "player_role": "A customer",
            "player_background": "You're running late for a meeting",
            "primary_goal": "Order a coffee and get Wi-Fi password",
            "primary_success_criteria": "Successfully order and get password",
            "secondary_goals": [
                {"id": "polite", "description": "Use polite expressions"}
            ],
            "vocab_booster": [
                {"word": "latte", "meaning": "coffee with milk"}
            ],
            "luna_briefing": "This is a casual interaction",
            "cultural_notes": ["Tipping is expected in US coffee shops"]
        }

        scenario = generator.generate(user_preference="casual conversation")

        assert scenario.title == "Coffee Shop Encounter"
        assert scenario.npc_name == "Sarah"
        assert len(scenario.vocab_booster) > 0


def test_generate_full_schema_scenario():
    """测试生成完整 Schema 的场景"""
    generator = ScenarioGenerator(api_key="test-key")

    # 模拟完整 Schema 的 LLM 响应
    full_schema_response = {
        # scene 部分
        "title": "The Impossible Refund",
        "setting": "A high-end electronics store in London, 15 minutes before closing time.",
        "atmosphere": "Tense but professional",
        "cultural_notes": ["British customer service tends to be polite but firm"],

        # npc 部分
        "npc_name": "Margaret Chen",
        "npc_role": "Store Manager",
        "npc_personality": "professional, slightly impatient, rule-follower",
        "npc_hidden_motive": "She's worried about her performance review",
        "npc_speech_style": "British English, formal",
        "npc_opening_line": "Good evening, sir. How may I help you?",

        # player 部分
        "player_role": "A frustrated customer",
        "player_background": "You bought a laptop 3 days ago that keeps crashing",
        "player_constraints": ["You need to catch a flight in 2 hours"],

        # objectives 部分
        "primary_goal": "Get a full refund for the laptop",
        "primary_success_criteria": "NPC agrees to process refund",
        "secondary_goals": [
            {
                "id": "polite_persistence",
                "description": "Use at least 3 polite persistence phrases",
                "reward_text": "Diplomatic Warrior +20 XP"
            }
        ],
        "hidden_goal": {
            "description": "Make Margaret smile or laugh",
            "trigger": "Emotional connection detected",
            "reward_text": "Human Connection +30 XP"
        },

        # vocab_booster 部分
        "vocab_booster": [
            {"word": "entitled", "meaning": "having a right to something", "example": "I'm entitled to a refund"}
        ],

        # luna_briefing 部分
        "luna_briefing": "Alright, listen up. Margaret has been dealing with angry customers all day.",
        "luna_tips": ["Start with empathy", "Reference your rights, but don't wave them in her face"]
    }

    with patch.object(generator, '_call_llm') as mock_llm:
        mock_llm.return_value = full_schema_response

        scenario = generator.generate(
            user_preference="business negotiation",
            difficulty="intermediate",
            scenario_type="business"
        )

        # 验证核心字段
        assert scenario.title == "The Impossible Refund"
        assert scenario.setting == "A high-end electronics store in London, 15 minutes before closing time."
        assert scenario.atmosphere == "Tense but professional"

        # 验证 NPC 字段
        assert scenario.npc_name == "Margaret Chen"
        assert scenario.npc_role == "Store Manager"
        assert scenario.npc_personality == "professional, slightly impatient, rule-follower"
        assert scenario.npc_hidden_motive == "She's worried about her performance review"

        # 验证 player 字段
        assert scenario.player_role == "A frustrated customer"
        assert scenario.player_background == "You bought a laptop 3 days ago that keeps crashing"
        assert scenario.player_constraints == ["You need to catch a flight in 2 hours"]

        # 验证 objectives 字段
        assert scenario.primary_goal == "Get a full refund for the laptop"
        assert scenario.hidden_goal is not None
        assert scenario.hidden_goal["description"] == "Make Margaret smile or laugh"

        # 验证 vocab_booster
        assert len(scenario.vocab_booster) > 0
        assert scenario.vocab_booster[0]["word"] == "entitled"

        # 验证 luna_briefing
        assert scenario.luna_briefing == "Alright, listen up. Margaret has been dealing with angry customers all day."
        assert len(scenario.luna_tips) == 2

        # 验证 meta 字段自动生成
        assert scenario.scenario_id is not None
        assert scenario.difficulty_tier == "intermediate"
        assert scenario.tags == ["business"]


def test_scenario_to_dict_includes_all_fields():
    """测试场景序列化包含所有字段"""
    scenario = Scenario(
        scenario_id="test-123",
        title="Test Scene",
        setting="Test setting",
        atmosphere="Test atmosphere",
        npc_name="Test NPC",
        npc_role="Test Role",
        npc_personality="Test personality",
        npc_hidden_motive="Test motive",
        npc_speech_style="Test style",
        npc_opening_line="Hello",
        player_role="Test player",
        player_background="Test background",
        player_constraints=["constraint1"],
        primary_goal="Test goal",
        primary_success_criteria="Test criteria",
        secondary_goals=[{"id": "test", "description": "test goal"}],
        hidden_goal={"description": "hidden", "trigger": "trigger"},
        vocab_booster=[{"word": "test", "meaning": "test meaning"}],
        luna_briefing="Test briefing",
        luna_tips=["tip1", "tip2"],
        cultural_notes=["note1"],
        difficulty_tier="intermediate",
        tags=["test"],
        version="1.0.0"
    )

    data = scenario.to_dict()

    # 验证所有关键字段都存在
    assert "scenario_id" in data
    assert "title" in data
    assert "setting" in data
    assert "atmosphere" in data
    assert "npc_name" in data
    assert "npc_hidden_motive" in data
    assert "player_constraints" in data
    assert "hidden_goal" in data
    assert "luna_tips" in data

    # 验证值正确
    assert data["atmosphere"] == "Test atmosphere"
    assert data["player_constraints"] == ["constraint1"]
    assert data["hidden_goal"]["description"] == "hidden"
    assert data["luna_tips"] == ["tip1", "tip2"]
