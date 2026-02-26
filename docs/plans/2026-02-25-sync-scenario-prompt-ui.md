# 场景模式系统提示词 UI 同步修复计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 修复场景模式下前端系统提示词 UI 与后端实际使用的场景提示词不同步的问题

**Architecture:** 在 `loadScenario()` 中调用 `setSystemPrompt()` 更新前端提示词状态，使 UI 显示与后端一致。同时生成场景提示词预览文本供用户查看。

**Tech Stack:** JavaScript (前端), 已有 `setSystemPrompt()` 和 `updatePromptDisplay()` 函数

---

## 问题分析

**现状：**
1. 后端 `/api/scenario-chat` 正确构建并使用场景提示词
2. 前端 `loadScenario()` 只调用 `displayScenarioBriefing()` 显示场景简报卡片
3. `systemPromptState.currentPrompt` 未更新，仍显示 localStorage 中的旧值
4. 用户困惑：UI 显示的不是 AI 实际使用的提示词

**解决方案：**
- 在进入场景模式时，生成场景提示词预览并更新 `systemPromptState`
- 使用已有的 `setSystemPrompt()` 函数（注意：不要保存到 localStorage，避免污染用户设置）

---

## Task 1: 编写前端提示词同步函数测试

**Files:**
- Create: `tests/test_scenario_prompt_sync.py`
- Modify: 无
- Test: `tests/test_scenario_prompt_sync.py`

**说明：** 由于这是前端 JavaScript 逻辑，无法用 pytest 直接测试。但我们可以在 `test_e2e_playwright.py` 中添加 E2E 测试来验证。先检查现有 E2E 测试结构。

---

## Task 2: 添加生成场景提示词预览的前端函数

**Files:**
- Modify: `static/app.js:2366` (在 `displayScenarioBriefing` 函数后添加)

**Step 1: 添加生成场景提示词预览的函数**

在 `displayScenarioBriefing` 函数后添加新函数：

```javascript
/**
 * 生成场景提示词预览文本（用于前端 UI 显示）
 * @param {Object} scenario - 场景数据
 * @returns {string} 场景提示词预览（简化版）
 */
function generateScenarioPromptPreview(scenario) {
    // 生成与后端 main.py:585-701 对应的提示词预览
    const parts = [];

    parts.push(`【场景练习模式】`);
    parts.push(`场景: ${scenario.title}`);
    parts.push(`设定: ${scenario.setting}`);

    if (scenario.atmosphere) {
        parts.push(`氛围: ${scenario.atmosphere}`);
    }

    parts.push(`---`);
    parts.push(`NPC: ${scenario.npc_name} (${scenario.npc_role})`);
    parts.push(`性格: ${scenario.npc_personality}`);

    if (scenario.npc_speech_style) {
        parts.push(`说话风格: ${scenario.npc_speech_style}`);
    }

    parts.push(`---`);
    parts.push(`你扮演: ${scenario.player_role}`);

    if (scenario.primary_goal) {
        parts.push(`目标: ${scenario.primary_goal}`);
    }

    return parts.join('\n');
}
```

**Step 2: 运行测试验证语法**

由于是前端代码，使用浏览器控制台或 ESLint 验证（如项目有配置）。

```bash
# 检查 JS 语法（如果有 node）
node --check static/app.js
```

Expected: 无错误输出

---

## Task 3: 修改 loadScenario 函数同步提示词 UI

**Files:**
- Modify: `static/app.js:2307-2313`

**Step 1: 修改 loadScenario 函数**

将 `loadScenario` 函数从：

```javascript
async function loadScenario() {
    const scenarioData = sessionStorage.getItem('practiceScenario');
    if (scenarioData) {
        currentScenario = JSON.parse(scenarioData);
        displayScenarioBriefing(currentScenario);
    }
}
```

修改为：

```javascript
async function loadScenario() {
    const scenarioData = sessionStorage.getItem('practiceScenario');
    if (scenarioData) {
        currentScenario = JSON.parse(scenarioData);
        displayScenarioBriefing(currentScenario);

        // 同步场景提示词到 UI（不保存到 localStorage，避免污染用户设置）
        const scenarioPromptPreview = generateScenarioPromptPreview(currentScenario);
        state.systemPromptState.currentPrompt = scenarioPromptPreview;
        elements.mainSystemPrompt.value = scenarioPromptPreview;
        elements.systemPrompt.value = scenarioPromptPreview;
        updatePromptDisplay();
    }
}
```

**Step 2: 检查语法**

```bash
node --check static/app.js
```

Expected: 无错误输出

---

## Task 4: 添加 E2E 测试验证场景提示词同步

**Files:**
- Modify: `tests/test_e2e_playwright.py`

**Step 1: 添加测试用例**

在现有 E2E 测试文件中添加场景提示词同步测试：

```python
def test_scenario_prompt_sync_in_practice_mode(page, live_server):
    """测试场景模式下系统提示词 UI 是否正确显示场景提示词"""
    from playwright.sync_api import sync_playwright

    # 模拟场景数据
    scenario = {
        "scenario_id": "test-scenario-001",
        "title": "咖啡店点餐",
        "setting": "一家温馨的咖啡店",
        "atmosphere": "轻松愉快",
        "npc_name": "Barista Emma",
        "npc_role": "咖啡师",
        "npc_personality": "友好热情",
        "npc_speech_style": "口语化、友好",
        "player_role": "顾客",
        "primary_goal": "成功点一杯咖啡"
    }

    # 访问主页并设置场景数据
    page.goto(f"http://localhost:{live_server}/?mode=practice")

    # 在 sessionStorage 中设置场景数据
    page.evaluate(f"sessionStorage.setItem('practiceScenario', '{json.dumps(scenario)}');")

    # 刷新页面触发 loadScenario
    page.reload()

    # 等待页面加载
    page.wait_for_selector('.scenario-briefing', timeout=5000)

    # 检查系统提示词预览是否包含场景信息
    prompt_preview = page.locator('#systemPromptPreview').text_content()

    assert '咖啡店点餐' in prompt_preview or '场景' in prompt_preview, \
        f"提示词预览应包含场景信息，实际: {prompt_preview}"
```

**Step 2: 运行测试验证**

```bash
uv run pytest tests/test_e2e_playwright.py::test_scenario_prompt_sync_in_practice_mode -v
```

Expected: PASS

---

## Task 5: 手动验收测试

**Step 1: 启动服务器**

```bash
uv run python main.py
```

**Step 2: 测试流程**

1. 访问 `/lobby`
2. 进行抽卡
3. 点击"开始练习"
4. 检查对话页面的系统提示词区域是否显示场景相关内容

**预期结果：**
- 系统提示词预览显示场景信息（如 "【场景练习模式】场景: xxx..."）
- 不再显示旧的默认提示词

---

## Task 6: 提交更改

```bash
git add static/app.js tests/test_e2e_playwright.py
git commit -m "fix(ui): 修复场景模式下系统提示词 UI 不同步问题

- 添加 generateScenarioPromptPreview() 函数生成场景提示词预览
- 修改 loadScenario() 在加载场景时同步更新提示词 UI
- 添加 E2E 测试验证提示词同步功能

问题：用户进入场景练习模式后，系统提示词区域仍显示旧值
原因：loadScenario() 只更新了场景简报，未同步提示词 UI
解决：在加载场景时更新 systemPromptState 和相关 UI 元素"
```

---

## 注意事项

1. **不保存到 localStorage**：场景提示词是临时的，不应该覆盖用户的自定义提示词设置
2. **与后端一致性**：`generateScenarioPromptPreview()` 生成的是简化版预览，后端仍使用完整版提示词
3. **退出场景模式**：用户退出场景模式后，应恢复原来的提示词（可在后续迭代中处理）
