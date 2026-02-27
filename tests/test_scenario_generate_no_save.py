"""测试场景生成不再自动保存"""
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from src.voice_chat.main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestScenarioGenerateNoAutoSave:
    """验证生成场景不会自动保存到场景库"""

    def test_generate_does_not_auto_save(self, client):
        """生成场景后，不应自动保存到场景库"""
        from src.voice_chat.services.scenario import get_scenario_manager

        manager = get_scenario_manager()
        count_before = len(manager.list_scenarios())

        # Mock generator 返回测试场景
        mock_scenario = MagicMock()
        mock_scenario.scenario_id = "auto-save-test-001"
        mock_scenario.to_dict.return_value = {
            "scenario_id": "auto-save-test-001",
            "title": "Test",
            "setting": "Test",
            "npc_name": "NPC",
            "npc_role": "Role"
        }

        # 修复: mock 需要在调用点进行 patch
        with patch('src.voice_chat.api.scenario.get_scenario_generator_instance') as mock_get_generator:
            mock_generator = MagicMock()
            mock_generator.generate.return_value = mock_scenario
            mock_get_generator.return_value = mock_generator

            response = client.post(
                "/api/scenarios/generate",
                json={"preference": "", "difficulty": "beginner"}
            )

            assert response.status_code == 200

        # 验证场景没有被自动保存
        count_after = len(manager.list_scenarios())
        assert count_after == count_before, "生成场景不应自动保存"

        # 验证场景不在管理器中
        saved = manager.get_scenario("auto-save-test-001")
        assert saved is None, "场景不应存在于管理器中"
