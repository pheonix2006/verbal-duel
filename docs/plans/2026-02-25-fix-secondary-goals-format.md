# 修复 secondary_goals 数据格式兼容性问题

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 修复 `scenario_chat` 函数中 `secondary_goals` 字段格式不兼容导致的 AttributeError

**Architecture:** 添加数据格式规范化逻辑，将旧格式（字典）转换为新格式（列表套字典），确保向后兼容

**Tech Stack:** Python, FastAPI, dataclasses

---

## 问题分析

### 根本原因
- **代码假设**：`secondary_goals` 是 `List[dict]` 格式，每个元素调用 `.get('description', ...)`
- **实际数据**：存在两种格式
  - 旧格式（字典）：`{"polite": "描述...", "clarification": "描述..."}`
  - 新格式（列表）：`[{"id": "xxx", "description": "xxx"}]`
- **错误触发**：当遍历字典格式的数据时，`for g in dict` 返回的是键（字符串），而非字典项

### 影响范围
1. `main.py:636-638` - `scenario_chat` 函数中的次要目标处理
2. 可能影响：`backend/shadow_evaluator.py` - 但该处数据来自 `scenario.to_dict()`，需要确认

---

## Task 1: 编写数据格式规范化工具函数

**Files:**
- Modify: `backend/scenario.py:56-70` (在 Scenario 类后添加)
- Test: `tests/test_scenario_format.py`

**Step 1: Write the failing test**

```python
# tests/test_scenario_format.py
import pytest
from backend.scenario import normalize_secondary_goals


class TestNormalizeSecondaryGoals:
    """测试 secondary_goals 格式规范化"""

    def test_normalize_dict_format(self):
        """测试字典格式转换为列表格式"""
        input_data = {
            "polite": "Use polite expressions",
            "clarification": "Ask for clarification"
        }
        result = normalize_secondary_goals(input_data)

        assert isinstance(result, list)
        assert len(result) == 2
        assert {"id": "polite", "description": "Use polite expressions"} in result
        assert {"id": "clarification", "description": "Ask for clarification"} in result

    def test_normalize_list_format_unchanged(self):
        """测试列表格式保持不变"""
        input_data = [
            {"id": "goal1", "description": "First goal"},
            {"id": "goal2", "description": "Second goal"}
        ]
        result = normalize_secondary_goals(input_data)

        assert result == input_data

    def test_normalize_empty_list(self):
        """测试空列表"""
        assert normalize_secondary_goals([]) == []

    def test_normalize_empty_dict(self):
        """测试空字典"""
        assert normalize_secondary_goals({}) == []

    def test_normalize_none(self):
        """测试 None 值"""
        assert normalize_secondary_goals(None) == []

    def test_normalize_list_with_missing_fields(self):
        """测试列表中缺少字段的项"""
        input_data = [
            {"id": "goal1"},  # 缺少 description
            {"description": "Second goal"}  # 缺少 id
        ]
        result = normalize_secondary_goals(input_data)

        assert len(result) == 2
        assert result[0] == {"id": "goal1", "description": ""}
        assert result[1] == {"id": "", "description": "Second goal"}
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_scenario_format.py -v`
Expected: FAIL - `ImportError: cannot import name 'normalize_secondary_goals'`

**Step 3: Write minimal implementation**

```python
# backend/scenario.py (在 Scenario 类后添加)

def normalize_secondary_goals(secondary_goals) -> List[dict]:
    """规范化 secondary_goals 数据格式

    将不同格式的 secondary_goals 转换为统一的列表套字典格式。

    Args:
        secondary_goals: 可能是以下格式之一：
            - Dict[str, str]: {"goal_id": "goal_description", ...}
            - List[dict]: [{"id": "...", "description": "..."}, ...]
            - None 或空值

    Returns:
        List[dict]: 统一的列表格式 [{"id": "...", "description": "..."}, ...]
    """
    if not secondary_goals:
        return []

    # 如果是字典格式（旧格式），转换为列表格式
    if isinstance(secondary_goals, dict):
        return [
            {"id": key, "description": value}
            for key, value in secondary_goals.items()
        ]

    # 如果是列表格式，确保每项都有 id 和 description 字段
    if isinstance(secondary_goals, list):
        normalized = []
        for item in secondary_goals:
            if isinstance(item, dict):
                normalized.append({
                    "id": item.get("id", ""),
                    "description": item.get("description", "")
                })
            else:
                # 非字典项，转为字符串后作为描述
                normalized.append({
                    "id": str(item),
                    "description": str(item)
                })
        return normalized

    # 其他类型，返回空列表
    return []
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_scenario_format.py -v`
Expected: PASS - 所有测试通过

**Step 5: Commit**

```bash
git add backend/scenario.py tests/test_scenario_format.py
git commit -m "feat(scenario): 添加 secondary_goals 格式规范化函数"
```

---

## Task 2: 在 scenario_chat 中应用格式规范化

**Files:**
- Modify: `main.py:635-640`

**Step 1: Write the failing test**

```python
# tests/test_scenario_chat.py (添加到现有文件或创建新文件)
import pytest
from unittest.mock import patch, MagicMock
from backend.scenario import Scenario


class TestScenarioChatFormat:
    """测试 scenario_chat 端点的格式兼容性"""

    def test_scenario_chat_with_dict_secondary_goals(self):
        """测试字典格式的 secondary_goals 不应导致 AttributeError"""
        from main import app
        from fastapi.testclient import TestClient

        # 创建一个使用字典格式 secondary_goals 的场景
        scenario = Scenario(
            scenario_id="test-dict-goals",
            title="Test Scenario",
            setting="Test setting",
            npc_name="Test NPC",
            npc_role="Test Role",
            secondary_goals={"goal1": "First goal", "goal2": "Second goal"}
        )

        with TestClient(app) as client:
            # Mock get_scenario_manager
            with patch('main.get_scenario_manager') as mock_manager:
                mock_mgr = MagicMock()
                mock_mgr.get_scenario.return_value = scenario
                mock_manager.return_value = mock_mgr

                # Mock 其他依赖
                with patch('main.get_chat_manager') as mock_chat:
                    mock_chat_mgr = MagicMock()
                    mock_chat_mgr.chat.return_value = (None, "Hello", None, "conv1", "Hi")
                    mock_chat.return_value = mock_chat_mgr

                    with patch('main.get_audio_processor') as mock_audio:
                        mock_audio_proc = MagicMock()
                        mock_audio_proc.validate_audio_data.return_value = True
                        mock_audio_proc.process_input_audio.return_value = "wav_data"
                        mock_audio.return_value = mock_audio_proc

                        with patch('main.get_shadow_evaluator') as mock_eval:
                            mock_eval.return_value = MagicMock()

                            response = client.post(
                                "/api/scenario-chat",
                                json={
                                    "scenario_id": "test-dict-goals",
                                    "audio_base64": "dGVzdA==",
                                    "audio_format": "wav"
                                }
                            )

                            # 不应该返回 500 错误
                            assert response.status_code != 500
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_scenario_chat.py -v -k "dict_secondary_goals"`
Expected: FAIL - `AttributeError: 'str' object has no attribute 'get'`

**Step 3: Write minimal implementation**

修改 `main.py:635-640`，在处理 secondary_goals 前调用规范化函数：

```python
# main.py (修改 scenario_chat 函数中的 secondary_goals 处理部分)

# 原代码 (line 635-640):
    if scenario.secondary_goals:
        secondary_text = "\n".join(
            f"- {g.get('description', g.get('id', '未知目标'))}"
            for g in scenario.secondary_goals
        )
        objectives_parts.append(f"次要挑战目标：\n{secondary_text}")

# 修改为:
    if scenario.secondary_goals:
        # 规范化数据格式（兼容字典和列表两种格式）
        from backend.scenario import normalize_secondary_goals
        normalized_goals = normalize_secondary_goals(scenario.secondary_goals)
        if normalized_goals:
            secondary_text = "\n".join(
                f"- {g.get('description') or g.get('id') or '未知目标'}"
                for g in normalized_goals
            )
            objectives_parts.append(f"次要挑战目标：\n{secondary_text}")
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_scenario_chat.py -v -k "dict_secondary_goals"`
Expected: PASS

**Step 5: Commit**

```bash
git add main.py tests/test_scenario_chat.py
git commit -m "fix(scenario-chat): 兼容 secondary_goals 字典格式"
```

---

## Task 3: 验证 shadow_evaluator 的兼容性

**Files:**
- Modify: `backend/shadow_evaluator.py:872` (如果需要)

**Step 1: Check current implementation**

检查 `shadow_evaluator.py` 中是否也需要同样的修复：

```python
# backend/shadow_evaluator.py:872-884
secondary_goals = scenario.get('secondary_goals', [])
for goal in secondary_goals:
    # ... goal.get('description', '') ...
```

如果 `scenario` 来自 `scenario.to_dict()`，且 `secondary_goals` 是旧格式字典，则同样会出问题。

**Step 2: Write the failing test (if needed)**

如果确认有问题，添加测试用例。

**Step 3: Apply fix (if needed)**

在 `shadow_evaluator.py` 中导入并使用 `normalize_secondary_goals`。

**Step 4: Run tests**

Run: `uv run pytest tests/test_shadow_evaluator.py -v`

**Step 5: Commit (if changes made)**

```bash
git add backend/shadow_evaluator.py
git commit -m "fix(shadow-evaluator): 兼容 secondary_goals 字典格式"
```

---

## Task 4: 运行完整测试套件验证

**Step 1: Run all tests**

Run: `uv run pytest tests/ -v`

Expected: 所有测试通过

**Step 2: Manual verification**

1. 启动服务器：`uv run python main.py`
2. 访问场景页面，选择一个使用字典格式 secondary_goals 的场景
3. 进行对话，确认不再出现 500 错误

---

## Summary

| Task | Description | Files Modified |
|------|-------------|----------------|
| 1 | 添加格式规范化工具函数 | `backend/scenario.py`, `tests/test_scenario_format.py` |
| 2 | 在 scenario_chat 中应用规范化 | `main.py`, `tests/test_scenario_chat.py` |
| 3 | 检查 shadow_evaluator 兼容性 | `backend/shadow_evaluator.py` (如果需要) |
| 4 | 完整测试验证 | - |

---

## 执行选项

计划已完成并保存到 `docs/plans/2026-02-25-fix-secondary-goals-format.md`。

**两种执行方式：**

**1. Subagent-Driven (当前会话)** - 每个任务派发子代理，任务间进行代码审查，快速迭代

**2. Parallel Session (新会话)** - 在新会话中使用 executing-plans 技能执行，批量执行带检查点

**选择哪种方式？**
