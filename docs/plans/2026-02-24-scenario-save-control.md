# 场景保存控制机制改造实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** 改造场景保存机制，使场景仅在用户明确操作时才保存（点击"保存到场景库"或"开始练习"）

**Architecture:**
- 后端：移除 `/api/scenarios/generate` 的自动保存逻辑，新增 `/api/scenarios/save` 端点
- 前端：为保存按钮添加事件绑定，实现按钮状态变化（已保存 ✓ + 禁用）
- 交互：重新抽卡时直接丢弃当前场景，不保存

**Tech Stack:** FastAPI, 原生 JavaScript, pytest

---

## Task 1: 清理测试数据

**Files:**
- Modify: `data/scenarios.json`

**Step 1: 备份并清空场景数据**

清空 `data/scenarios.json` 中的测试场景，只保留空结构：

```json
{
  "scenarios": []
}
```

**Step 2: 验证文件格式正确**

Run: `uv run python -c "import json; json.load(open('data/scenarios.json')); print('OK')"`
Expected: `OK`

**Step 3: Commit**

```bash
git add data/scenarios.json
git commit -m "chore: 清空测试场景数据"
```

---

## Task 2: 后端 - 新增保存场景 API 端点

**Files:**
- Create: `tests/test_scenario_save_api.py`
- Modify: `main.py`

**Step 1: 编写失败的测试**

在 `tests/test_scenario_save_api.py` 中：

```python
"""场景保存 API 测试"""
import base64
import os
import sys
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def client():
    """测试客户端"""
    return TestClient(app)


class TestSaveScenarioEndpoint:
    """POST /api/scenarios/save 端点测试"""

    def test_save_scenario_success(self, client):
        """测试成功保存场景"""
        # 准备一个完整的场景数据
        scenario_data = {
            "scenario_id": "test-save-001",
            "title": "Test Save Scenario",
            "setting": "A test setting",
            "npc_name": "Test NPC",
            "npc_role": "Test Role",
            "player_role": "Test Player",
            "primary_goal": "Test goal",
            "difficulty_tier": "beginner",
            "tags": ["test"]
        }

        response = client.post(
            "/api/scenarios/save",
            json=scenario_data
        )

        assert response.status_code == 200
        assert response.json()["success"] is True
        assert response.json()["scenario_id"] == "test-save-001"

        # 验证场景已被保存
        from backend.scenario import get_scenario_manager
        manager = get_scenario_manager()
        saved = manager.get_scenario("test-save-001")
        assert saved is not None
        assert saved.title == "Test Save Scenario"

        # 清理
        manager.delete_scenario("test-save-001")

    def test_save_scenario_with_minimal_fields(self, client):
        """测试仅必填字段保存场景"""
        minimal_data = {
            "scenario_id": "test-minimal-001",
            "title": "Minimal Scenario",
            "setting": "Minimal setting",
            "npc_name": "NPC",
            "npc_role": "Role"
        }

        response = client.post(
            "/api/scenarios/save",
            json=minimal_data
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

        # 清理
        from backend.scenario import get_scenario_manager
        get_scenario_manager().delete_scenario("test-minimal-001")

    def test_save_scenario_already_exists(self, client):
        """测试保存已存在的场景（应该覆盖）"""
        from backend.scenario import get_scenario_manager

        # 先保存一个场景
        manager = get_scenario_manager()
        scenario_data = {
            "scenario_id": "test-duplicate-001",
            "title": "Original Title",
            "setting": "Original setting",
            "npc_name": "NPC",
            "npc_role": "Role"
        }

        client.post("/api/scenarios/save", json=scenario_data)

        # 再次保存相同 ID 但不同标题
        scenario_data["title"] = "Updated Title"
        response = client.post("/api/scenarios/save", json=scenario_data)

        assert response.status_code == 200

        # 验证标题被更新
        saved = manager.get_scenario("test-duplicate-001")
        assert saved.title == "Updated Title"

        # 清理
        manager.delete_scenario("test-duplicate-001")
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_scenario_save_api.py -v`
Expected: FAIL - 端点不存在

**Step 3: 定义请求模型**

在 `main.py` 中添加 Pydantic 模型（在 `ScenarioGenerateRequest` 附近）：

```python
class ScenarioSaveRequest(BaseModel):
    """保存场景请求"""
    scenario_id: str
    title: str
    setting: str
    npc_name: str
    npc_role: str
    atmosphere: str = ""
    npc_personality: str = ""
    npc_hidden_motive: str = ""
    npc_speech_style: str = ""
    npc_opening_line: str = ""
    player_role: str = ""
    player_background: str = ""
    player_constraints: List[str] = []
    primary_goal: str = ""
    primary_success_criteria: str = ""
    secondary_goals: List[dict] = []
    hidden_goal: Optional[dict] = None
    vocab_booster: List[dict] = []
    luna_briefing: str = ""
    luna_tips: List[str] = []
    cultural_notes: List[str] = []
    difficulty_tier: str = "intermediate"
    tags: List[str] = []
    version: str = "1.0.0"
    created_at: str = ""
    user_rating: Optional[float] = None
    play_count: int = 0
```

**Step 4: 实现保存端点**

在 `main.py` 中添加端点（在 `generate_scenario` 之后）：

```python
@app.post("/api/scenarios/save")
def save_scenario(request: ScenarioSaveRequest):
    """保存场景到场景库"""
    try:
        manager = get_scenario_manager()

        # 从请求创建 Scenario 对象
        scenario = Scenario(**request.model_dump())

        # 保存到场景库
        manager._scenarios[scenario.scenario_id] = scenario
        manager._save_scenarios()

        return {"success": True, "scenario_id": scenario.scenario_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**Step 5: 运行测试确认通过**

Run: `uv run pytest tests/test_scenario_save_api.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add tests/test_scenario_save_api.py main.py
git commit -m "feat(api): 新增 POST /api/scenarios/save 端点"
```

---

## Task 3: 后端 - 移除生成时的自动保存逻辑

**Files:**
- Create: `tests/test_scenario_generate_no_save.py`
- Modify: `main.py:496-515`

**Step 1: 编写失败的测试**

在 `tests/test_scenario_generate_no_save.py` 中：

```python
"""测试场景生成不再自动保存"""
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestScenarioGenerateNoAutoSave:
    """验证生成场景不会自动保存到场景库"""

    def test_generate_does_not_auto_save(self, client):
        """生成场景后，不应自动保存到场景库"""
        from backend.scenario import get_scenario_manager

        # 记录生成前的场景数量
        manager = get_scenario_manager()
        count_before = len(manager.list_scenarios())

        # Mock generator 返回一个测试场景
        mock_scenario = MagicMock()
        mock_scenario.scenario_id = "auto-save-test-001"
        mock_scenario.to_dict.return_value = {
            "scenario_id": "auto-save-test-001",
            "title": "Test",
            "setting": "Test",
            "npc_name": "NPC",
            "npc_role": "Role"
        }

        with patch('main.get_scenario_generator') as mock_get_generator:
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
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_scenario_generate_no_save.py -v`
Expected: FAIL - 当前实现会自动保存

**Step 3: 修改生成端点**

修改 `main.py` 中的 `generate_scenario` 函数：

```python
@app.post("/api/scenarios/generate")
def generate_scenario(request: ScenarioGenerateRequest):
    """生成新场景（不自动保存）"""
    try:
        generator = get_scenario_generator()

        scenario = generator.generate(
            user_preference=request.preference,
            difficulty=request.difficulty,
            scenario_type=request.scenario_type
        )

        # 不再自动保存，只返回场景数据
        return scenario.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_scenario_generate_no_save.py -v`
Expected: PASS

**Step 5: 运行全部场景相关测试确保无回归**

Run: `uv run pytest tests/test_scenario*.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add tests/test_scenario_generate_no_save.py main.py
git commit -m "refactor(api): 移除生成场景时的自动保存逻辑"
```

---

## Task 4: 前端 - 实现保存按钮功能

**Files:**
- Create: `tests/e2e/test_scenario_save_button.py`
- Modify: `static/lobby.js`

**Step 1: 编写 E2E 测试**

在 `tests/e2e/test_scenario_save_button.py` 中：

```python
"""保存按钮 E2E 测试"""
import pytest
from playwright.sync_api import Page, expect


@pytest.mark.e2e
def test_save_button_saves_scenario(page: Page):
    """测试点击保存按钮后场景被保存"""
    # 导航到 lobby 页面
    page.goto("http://localhost:8001/lobby")

    # 点击抽卡
    page.click("#drawButton")

    # 等待场景卡片出现
    page.wait_for_selector("#drawResult:not(.hidden)", timeout=30000)

    # 记录场景标题
    title = page.text_content("#cardTitle")

    # 点击保存按钮
    save_btn = page.locator("#saveScenarioBtn")
    expect(save_btn).to_be_visible()
    save_btn.click()

    # 验证按钮状态变化
    expect(save_btn).to_have_text("已保存 ✓")
    expect(save_btn).to_be_disabled()

    # 切换到场景库
    page.click(".nav-btn[data-tab='library']")

    # 验证场景出现在列表中
    library_card = page.locator(f".library-card:has-text('{title}')")
    expect(library_card).to_be_visible()


@pytest.mark.e2e
def test_save_button_disabled_after_save(page: Page):
    """测试保存后按钮被禁用，无法重复保存"""
    page.goto("http://localhost:8001/lobby")

    page.click("#drawButton")
    page.wait_for_selector("#drawResult:not(.hidden)", timeout=30000)

    save_btn = page.locator("#saveScenarioBtn")
    save_btn.click()

    # 验证按钮被禁用
    expect(save_btn).to_be_disabled()

    # 多次点击不应有反应
    save_btn.click(force=True)  # force=True 强制点击禁用元素
    expect(save_btn).to_have_text("已保存 ✓")
```

**Step 2: 实现保存按钮逻辑**

在 `static/lobby.js` 中添加状态和事件处理：

```javascript
// 状态管理 - 添加保存状态追踪
const state = {
    currentScenario: null,
    scenarios: [],
    isScenarioSaved: false  // 追踪当前场景是否已保存
};

// 在 drawScenario 函数中，成功获取场景后重置保存状态
// 在 displayScenarioCard 函数调用后添加：
// state.isScenarioSaved = false;
// updateSaveButton();

// 新增：更新保存按钮状态
function updateSaveButton() {
    const btn = elements.saveScenarioBtn;
    if (state.isScenarioSaved) {
        btn.textContent = '已保存 ✓';
        btn.disabled = true;
        btn.classList.add('saved');
    } else {
        btn.textContent = '保存到场景库';
        btn.disabled = false;
        btn.classList.remove('saved');
    }
}

// 新增：保存场景到库
async function saveCurrentScenario() {
    if (!state.currentScenario || state.isScenarioSaved) {
        return;
    }

    try {
        const response = await fetch('/api/scenarios/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(state.currentScenario)
        });

        if (response.ok) {
            state.isScenarioSaved = true;
            updateSaveButton();
        } else {
            alert('保存失败，请重试');
        }
    } catch (error) {
        console.error('保存场景失败:', error);
        alert('保存失败，请检查网络连接');
    }
}

// 绑定保存按钮事件（在 DOMContentLoaded 或直接添加）
elements.saveScenarioBtn.addEventListener('click', saveCurrentScenario);
```

**Step 3: 修改 drawScenario 函数**

在 `displayScenarioCard(scenario);` 之后添加：

```javascript
// 重置保存状态
state.isScenarioSaved = false;
updateSaveButton();
```

**Step 4: 修改开始练习按钮**

在 `elements.startPracticeBtn` 的事件处理中，跳转前先保存：

```javascript
elements.startPracticeBtn.addEventListener('click', async () => {
    if (state.currentScenario) {
        // 如果还没保存，先保存
        if (!state.isScenarioSaved) {
            await saveCurrentScenario();
        }
        // 将场景信息存储到 sessionStorage
        sessionStorage.setItem('practiceScenario', JSON.stringify(state.currentScenario));
        // 跳转到对话页面
        window.location.href = '/?mode=practice';
    }
});
```

**Step 5: 运行测试（需要服务器运行）**

Run: `uv run pytest tests/e2e/test_scenario_save_button.py -v -m e2e`
Expected: PASS

**Step 6: Commit**

```bash
git add tests/e2e/test_scenario_save_button.py static/lobby.js
git commit -m "feat(lobby): 实现场景保存按钮功能"
```

---

## Task 5: 前端 - 添加保存按钮样式

**Files:**
- Modify: `static/style.css`

**Step 1: 添加保存按钮样式**

在 `static/style.css` 中添加：

```css
/* 保存按钮已保存状态 */
.secondary-btn.saved {
    background-color: #28a745;
    color: white;
    cursor: default;
    opacity: 0.8;
}

.secondary-btn.saved:hover {
    background-color: #28a745;
    transform: none;
}
```

**Step 2: 手动验证样式**

启动服务器并检查保存按钮点击后的视觉效果。

**Step 3: Commit**

```bash
git add static/style.css
git commit -m "style: 添加保存按钮已保存状态样式"
```

---

## Task 6: 集成测试和最终验证

**Files:**
- Modify: `tests/test_scenario_api.py` (更新现有测试)

**Step 1: 更新现有测试**

修改 `tests/test_scenario_api.py` 中的 `test_generate_scenario`，验证生成不保存：

```python
def test_generate_scenario(client):
    """测试生成场景（不自动保存）"""
    from backend.scenario import get_scenario_manager

    manager = get_scenario_manager()
    count_before = len(manager.list_scenarios())

    response = client.post(
        "/api/scenarios/generate",
        json={"preference": "casual conversation", "difficulty": "beginner"}
    )

    # 可能因为没有 API key 而失败，但结构应该正确
    assert response.status_code in [200, 500]

    # 如果成功，验证没有自动保存
    if response.status_code == 200:
        count_after = len(manager.list_scenarios())
        assert count_after == count_before, "生成场景不应自动保存"
```

**Step 2: 运行所有场景相关测试**

Run: `uv run pytest tests/test_scenario*.py -v`
Expected: PASS

**Step 3: 手动端到端验证**

1. 启动服务器：`uv run python main.py`
2. 打开 http://localhost:8001/lobby
3. 抽卡 → 验证场景显示
4. 点击"保存到场景库" → 验证按钮变为"已保存 ✓"并禁用
5. 切换到"场景库" Tab → 验证场景出现在列表中
6. 重新抽卡 → 验证新场景出现，保存按钮恢复可点击
7. 抽卡后直接点击"开始练习" → 验证跳转成功
8. 返回场景库 → 验证该场景也被保存了

**Step 4: Final Commit**

```bash
git add tests/test_scenario_api.py
git commit -m "test: 更新场景生成测试，验证不自动保存"
```

---

## 完成检查清单

- [ ] Task 1: 清理测试数据
- [ ] Task 2: 后端 - 新增保存场景 API 端点
- [ ] Task 3: 后端 - 移除生成时的自动保存逻辑
- [ ] Task 4: 前端 - 实现保存按钮功能
- [ ] Task 5: 前端 - 添加保存按钮样式
- [ ] Task 6: 集成测试和最终验证
