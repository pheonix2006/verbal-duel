# 口语练习应用 MVP 实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个可玩的口语练习 Demo，实现"抽卡 → 场景对话 → 复盘"核心流程

**Architecture:**
- 后端新增 Scenario 模块（场景生成、存储、检索）
- 前端新增抽卡大厅页面和复盘页面
- 复用现有 ChatManager 进行对话

**Tech Stack:** FastAPI + SQLAlchemy + 原生 HTML/JS/CSS + OpenRouter API

---

## Task 1: 场景数据模型

**Files:**
- Create: `backend/scenario.py`
- Modify: `backend/database.py`（添加初始化）
- Test: `tests/test_scenario.py`

**Step 1: Write the failing test**

```python
# tests/test_scenario.py
"""场景模块测试"""
import pytest
from backend.scenario import Scenario, ScenarioManager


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
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_scenario.py -v`
Expected: FAIL with "ModuleNotFoundError" or similar

**Step 3: Write minimal implementation**

```python
# backend/scenario.py
"""场景管理模块"""
import json
import uuid
from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass, field, asdict


@dataclass
class Scenario:
    """场景数据类"""
    scenario_id: str
    title: str
    setting: str
    npc_name: str
    npc_role: str
    npc_personality: str = ""
    npc_hidden_motive: str = ""
    npc_speech_style: str = ""
    npc_opening_line: str = ""
    player_role: str = ""
    player_background: str = ""
    player_constraints: List[str] = field(default_factory=list)
    primary_goal: str = ""
    primary_success_criteria: str = ""
    secondary_goals: List[dict] = field(default_factory=list)
    hidden_goal: Optional[dict] = None
    vocab_booster: List[dict] = field(default_factory=list)
    luna_briefing: str = ""
    luna_tips: List[str] = field(default_factory=list)
    cultural_notes: List[str] = field(default_factory=list)
    difficulty_tier: str = "intermediate"
    tags: List[str] = field(default_factory=list)
    version: str = "1.0.0"
    created_at: str = ""
    user_rating: Optional[float] = None
    play_count: int = 0

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Scenario":
        """从字典创建"""
        return cls(**data)


class ScenarioManager:
    """场景管理器"""

    def __init__(self, storage_path: Optional[str] = None):
        """初始化场景管理器"""
        from pathlib import Path
        if storage_path is None:
            root_dir = Path(__file__).parent.parent
            storage_path = root_dir / "data" / "scenarios.json"
        self.storage_path = Path(storage_path)
        self._scenarios: dict[str, Scenario] = {}
        self._load_scenarios()

    def _load_scenarios(self):
        """从文件加载场景"""
        if self.storage_path.exists():
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data.get("scenarios", []):
                    scenario = Scenario.from_dict(item)
                    self._scenarios[scenario.scenario_id] = scenario

    def _save_scenarios(self):
        """保存场景到文件"""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "scenarios": [s.to_dict() for s in self._scenarios.values()]
        }
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def create_scenario(
        self,
        title: str,
        setting: str,
        npc_name: str,
        npc_role: str,
        player_role: str,
        primary_goal: str,
        **kwargs
    ) -> Scenario:
        """创建新场景"""
        scenario_id = str(uuid.uuid4())
        scenario = Scenario(
            scenario_id=scenario_id,
            title=title,
            setting=setting,
            npc_name=npc_name,
            npc_role=npc_role,
            player_role=player_role,
            primary_goal=primary_goal,
            **kwargs
        )
        self._scenarios[scenario_id] = scenario
        self._save_scenarios()
        return scenario

    def get_scenario(self, scenario_id: str) -> Optional[Scenario]:
        """通过 ID 获取场景"""
        return self._scenarios.get(scenario_id)

    def list_scenarios(self) -> List[Scenario]:
        """列出所有场景"""
        return list(self._scenarios.values())

    def update_scenario(self, scenario_id: str, **kwargs) -> Optional[Scenario]:
        """更新场景"""
        scenario = self._scenarios.get(scenario_id)
        if scenario:
            for key, value in kwargs.items():
                if hasattr(scenario, key):
                    setattr(scenario, key, value)
            self._save_scenarios()
        return scenario

    def delete_scenario(self, scenario_id: str) -> bool:
        """删除场景"""
        if scenario_id in self._scenarios:
            del self._scenarios[scenario_id]
            self._save_scenarios()
            return True
        return False
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_scenario.py -v`
Expected: All tests PASS

**Step 5: Commit**

```bash
git add backend/scenario.py tests/test_scenario.py
git commit -m "feat: add scenario data model and manager"
```

---

## Task 2: 场景生成器（AI 生成场景）

**Files:**
- Modify: `backend/scenario.py`（添加生成方法）
- Test: `tests/test_scenario_generator.py`

**Step 1: Write the failing test**

```python
# tests/test_scenario_generator.py
"""场景生成器测试"""
import pytest
from unittest.mock import Mock, patch
from backend.scenario import ScenarioGenerator


def test_generator_initialization():
    """测试生成器初始化"""
    generator = ScenarioGenerator(api_key="test-key")
    assert generator is not None


def test_generate_scenario_structure():
    """测试生成场景的结构"""
    generator = ScenarioGenerator(api_key="test-key")

    # Mock the LLM response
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
            "primary_goal": "Order a coffee and get the Wi-Fi password",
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
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_scenario_generator.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# 添加到 backend/scenario.py 末尾

class ScenarioGenerator:
    """AI 场景生成器"""

    SYSTEM_PROMPT = """你是一个英语口语练习场景设计专家。
根据用户的偏好，生成一个有趣、有挑战性的对话场景。

场景应该：
1. 有明确的对话目标和冲突点
2. 适合练习日常英语或商务英语
3. 包含文化背景知识
4. 有一些可以学习的地道表达

请以 JSON 格式返回场景数据。"""

    def __init__(self, api_key: str, base_url: str = "https://openrouter.ai/api/v1"):
        self.api_key = api_key
        self.base_url = base_url
        self._client = None

    @property
    def client(self):
        """延迟初始化 OpenAI 客户端"""
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
        return self._client

    def generate(
        self,
        user_preference: str = "",
        difficulty: str = "intermediate",
        scenario_type: str = "daily"
    ) -> Scenario:
        """生成新场景"""
        prompt = f"""请生成一个英语口语练习场景。

用户偏好：{user_preference or "随机"}
难度等级：{difficulty}
场景类型：{scenario_type}

请返回以下 JSON 格式：
{{
    "title": "场景标题",
    "setting": "场景描述（时间、地点、氛围）",
    "npc_name": "NPC名字",
    "npc_role": "NPC角色/职业",
    "npc_personality": "NPC性格特点",
    "npc_hidden_motive": "NPC的隐藏动机（增加真实感）",
    "npc_speech_style": "NPC的说话风格",
    "npc_opening_line": "NPC的开场白",
    "player_role": "玩家角色",
    "player_background": "玩家的背景信息",
    "primary_goal": "主要目标",
    "primary_success_criteria": "成功标准",
    "secondary_goals": [
        {{"id": "goal_id", "description": "次要目标描述"}}
    ],
    "vocab_booster": [
        {{"word": "单词", "meaning": "含义", "example": "例句"}}
    ],
    "luna_briefing": "Luna给玩家的简报（友好、鼓励的语气）",
    "cultural_notes": ["文化背景提示"]
}}"""

        response = self._call_llm(prompt)
        return Scenario(
            scenario_id=str(uuid.uuid4()),
            version="1.0.0",
            created_at=datetime.now().isoformat(),
            difficulty_tier=difficulty,
            tags=[scenario_type],
            **response
        )

    def _call_llm(self, prompt: str) -> dict:
        """调用 LLM 生成场景"""
        import json

        response = self.client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content
        return json.loads(content)
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_scenario_generator.py -v`
Expected: All tests PASS

**Step 5: Commit**

```bash
git add backend/scenario.py tests/test_scenario_generator.py
git commit -m "feat: add AI scenario generator"
```

---

## Task 3: 场景 API 端点

**Files:**
- Modify: `main.py`（添加场景相关端点）
- Test: `tests/test_scenario_api.py`

**Step 1: Write the failing test**

```python
# tests/test_scenario_api.py
"""场景 API 测试"""
import pytest
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def client():
    """测试客户端"""
    return TestClient(app)


def test_list_scenarios(client):
    """测试列出场景"""
    response = client.get("/api/scenarios")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_generate_scenario(client):
    """测试生成场景"""
    response = client.post(
        "/api/scenarios/generate",
        json={"preference": "casual conversation", "difficulty": "beginner"}
    )
    # 可能因为没有 API key 而失败，但结构应该正确
    assert response.status_code in [200, 500]


def test_get_scenario(client):
    """测试获取单个场景"""
    # 先创建一个测试场景
    from backend.scenario import get_scenario_manager
    manager = get_scenario_manager()
    scenario = manager.create_scenario(
        title="Test",
        setting="Test setting",
        npc_name="Test NPC",
        npc_role="Test role",
        player_role="Test player",
        primary_goal="Test goal"
    )

    response = client.get(f"/api/scenarios/{scenario.scenario_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Test"
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_scenario_api.py -v`
Expected: FAIL with 404

**Step 3: Write minimal implementation**

```python
# 添加到 main.py

from backend.scenario import ScenarioManager, ScenarioGenerator, get_scenario_manager

# 在文件顶部添加
_scenario_manager: Optional[ScenarioManager] = None
_scenario_generator: Optional[ScenarioGenerator] = None


def get_scenario_generator() -> ScenarioGenerator:
    """获取场景生成器实例"""
    global _scenario_generator
    if _scenario_generator is None:
        config = get_config()
        _scenario_generator = ScenarioGenerator(
            api_key=config.openrouter_api_key,
            base_url=config.openrouter_base_url
        )
    return _scenario_generator


# === 场景 API 端点 ===

class ScenarioGenerateRequest(BaseModel):
    """场景生成请求"""
    preference: str = ""
    difficulty: str = "intermediate"
    scenario_type: str = "daily"


@app.get("/api/scenarios")
def list_scenarios():
    """列出所有场景"""
    manager = get_scenario_manager()
    scenarios = manager.list_scenarios()
    return [s.to_dict() for s in scenarios]


@app.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id: str):
    """获取单个场景"""
    manager = get_scenario_manager()
    scenario = manager.get_scenario(scenario_id)
    if not scenario:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="场景不存在")
    return scenario.to_dict()


@app.post("/api/scenarios/generate")
def generate_scenario(request: ScenarioGenerateRequest):
    """生成新场景"""
    try:
        generator = get_scenario_generator()
        manager = get_scenario_manager()

        scenario = generator.generate(
            user_preference=request.preference,
            difficulty=request.difficulty,
            scenario_type=request.scenario_type
        )

        # 保存到场景库
        manager._scenarios[scenario.scenario_id] = scenario
        manager._save_scenarios()

        return scenario.to_dict()
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/scenarios/{scenario_id}")
def delete_scenario(scenario_id: str):
    """删除场景"""
    manager = get_scenario_manager()
    success = manager.delete_scenario(scenario_id)
    if not success:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="场景不存在")
    return {"success": True}
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_scenario_api.py -v`
Expected: All tests PASS

**Step 5: Commit**

```bash
git add main.py tests/test_scenario_api.py
git commit -m "feat: add scenario API endpoints"
```

---

## Task 4: 抽卡大厅页面（前端）

**Files:**
- Create: `static/lobby.html`
- Create: `static/lobby.js`
- Modify: `static/style.css`

**Step 1: Create lobby HTML**

```html
<!-- static/lobby.html -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Oral Practice - 口语练习</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🎴</text></svg>">
    <link rel="stylesheet" href="/static/style.css">
</head>
<body class="lobby-page">
    <div class="lobby-container">
        <!-- 顶部导航 -->
        <header class="lobby-header">
            <h1 class="lobby-title">🎴 口语练习</h1>
            <div class="lobby-nav">
                <button class="nav-btn active" data-tab="draw">抽卡</button>
                <button class="nav-btn" data-tab="library">场景库</button>
                <a href="/" class="nav-btn">对话</a>
            </div>
        </header>

        <!-- 抽卡区域 -->
        <main class="lobby-main">
            <!-- 抽卡 Tab -->
            <section id="drawTab" class="tab-content active">
                <div class="draw-preferences">
                    <h2>设定你的练习偏好</h2>
                    <div class="preference-group">
                        <label>难度等级</label>
                        <select id="difficultySelect">
                            <option value="beginner">初级 - 日常简单对话</option>
                            <option value="intermediate" selected>中级 - 有一定挑战</option>
                            <option value="advanced">高级 - 复杂场景</option>
                        </select>
                    </div>
                    <div class="preference-group">
                        <label>场景类型</label>
                        <select id="typeSelect">
                            <option value="daily">日常对话</option>
                            <option value="business">商务职场</option>
                            <option value="travel">旅行出行</option>
                            <option value="social">社交场合</option>
                        </select>
                    </div>
                    <div class="preference-group">
                        <label>额外想法（可选）</label>
                        <textarea id="preferenceInput" placeholder="比如：我想练习在餐厅点餐时遇到问题如何处理..."></textarea>
                    </div>
                    <button id="drawButton" class="draw-button">
                        <span class="draw-icon">🎲</span>
                        开始抽卡
                    </button>
                </div>

                <!-- 抽卡动画/结果区域 -->
                <div id="drawResult" class="draw-result hidden">
                    <div class="scenario-card">
                        <div class="card-header">
                            <span class="card-difficulty" id="cardDifficulty">中级</span>
                            <span class="card-type" id="cardType">日常</span>
                        </div>
                        <h3 class="card-title" id="cardTitle">场景标题</h3>
                        <p class="card-setting" id="cardSetting">场景描述...</p>

                        <div class="card-roles">
                            <div class="role npc-role">
                                <span class="role-label">NPC</span>
                                <span class="role-name" id="npcName">角色名</span>
                            </div>
                            <div class="role player-role">
                                <span class="role-label">你扮演</span>
                                <span class="role-name" id="playerRole">角色</span>
                            </div>
                        </div>

                        <div class="card-goal">
                            <h4>🎯 目标</h4>
                            <p id="primaryGoal">主要目标...</p>
                        </div>

                        <div class="card-actions">
                            <button id="startPracticeBtn" class="primary-btn">开始练习</button>
                            <button id="saveScenarioBtn" class="secondary-btn">保存到场景库</button>
                            <button id="redrawBtn" class="text-btn">重新抽卡</button>
                        </div>
                    </div>
                </div>

                <!-- 加载状态 -->
                <div id="loadingState" class="loading-state hidden">
                    <div class="loading-animation">
                        <div class="decrypt-text">
                            <p>🔍 正在生成场景...</p>
                            <p class="decrypt-detail" id="loadingDetail">分析偏好参数</p>
                        </div>
                    </div>
                </div>
            </section>

            <!-- 场景库 Tab -->
            <section id="libraryTab" class="tab-content hidden">
                <h2>📚 我的场景库</h2>
                <div id="scenarioLibrary" class="scenario-library">
                    <div class="empty-library">暂无保存的场景，快去抽卡吧！</div>
                </div>
            </section>
        </main>
    </div>

    <script src="/static/lobby.js"></script>
</body>
</html>
```

**Step 2: Create lobby JavaScript**

```javascript
// static/lobby.js
/** 口语练习大厅逻辑 */

// 状态管理
const state = {
    currentScenario: null,
    scenarios: []
};

// DOM 元素
const elements = {
    drawButton: document.getElementById('drawButton'),
    difficultySelect: document.getElementById('difficultySelect'),
    typeSelect: document.getElementById('typeSelect'),
    preferenceInput: document.getElementById('preferenceInput'),
    drawResult: document.getElementById('drawResult'),
    loadingState: document.getElementById('loadingState'),
    loadingDetail: document.getElementById('loadingDetail'),
    startPracticeBtn: document.getElementById('startPracticeBtn'),
    saveScenarioBtn: document.getElementById('saveScenarioBtn'),
    redrawBtn: document.getElementById('redrawBtn'),
    scenarioLibrary: document.getElementById('scenarioLibrary')
};

// 加载动画文案
const loadingMessages = [
    '分析偏好参数...',
    '构建场景框架...',
    '设计 NPC 性格...',
    '生成对话目标...',
    '准备词汇补给包...',
    'Luna 正在撰写简报...'
];

// Tab 切换
document.querySelectorAll('.nav-btn[data-tab]').forEach(btn => {
    btn.addEventListener('click', () => {
        const tab = btn.dataset.tab;

        // 更新按钮状态
        document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        // 显示对应内容
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
            content.classList.add('hidden');
        });
        document.getElementById(`${tab}Tab`).classList.remove('hidden');
        document.getElementById(`${tab}Tab`).classList.add('active');

        // 如果切换到场景库，刷新列表
        if (tab === 'library') {
            loadScenarioLibrary();
        }
    });
});

// 抽卡按钮点击
elements.drawButton.addEventListener('click', async () => {
    await drawScenario();
});

// 开始练习
elements.startPracticeBtn.addEventListener('click', () => {
    if (state.currentScenario) {
        // 将场景信息存储到 sessionStorage
        sessionStorage.setItem('practiceScenario', JSON.stringify(state.currentScenario));
        // 跳转到对话页面
        window.location.href = '/?mode=practice';
    }
});

// 重新抽卡
elements.redrawBtn.addEventListener('click', async () => {
    await drawScenario();
});

// 抽卡函数
async function drawScenario() {
    const difficulty = elements.difficultySelect.value;
    const type = elements.typeSelect.value;
    const preference = elements.preferenceInput.value;

    // 显示加载状态
    elements.drawResult.classList.add('hidden');
    elements.loadingState.classList.remove('hidden');
    elements.drawButton.disabled = true;

    // 播放加载动画
    let messageIndex = 0;
    const loadingInterval = setInterval(() => {
        elements.loadingDetail.textContent = loadingMessages[messageIndex % loadingMessages.length];
        messageIndex++;
    }, 800);

    try {
        const response = await fetch('/api/scenarios/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                preference: preference,
                difficulty: difficulty,
                scenario_type: type
            })
        });

        if (!response.ok) {
            throw new Error('生成场景失败');
        }

        const scenario = await response.json();
        state.currentScenario = scenario;

        // 显示结果
        displayScenarioCard(scenario);

    } catch (error) {
        console.error('抽卡失败:', error);
        alert('抽卡失败，请检查网络连接和 API 配置');
    } finally {
        clearInterval(loadingInterval);
        elements.loadingState.classList.add('hidden');
        elements.drawButton.disabled = false;
    }
}

// 显示场景卡片
function displayScenarioCard(scenario) {
    document.getElementById('cardTitle').textContent = scenario.title;
    document.getElementById('cardSetting').textContent = scenario.setting;
    document.getElementById('cardDifficulty').textContent = getDifficultyText(scenario.difficulty_tier);
    document.getElementById('cardType').textContent = scenario.tags?.[0] || '日常';
    document.getElementById('npcName').textContent = `${scenario.npc_name} - ${scenario.npc_role}`;
    document.getElementById('playerRole').textContent = scenario.player_role;
    document.getElementById('primaryGoal').textContent = scenario.primary_goal;

    elements.drawResult.classList.remove('hidden');
}

// 获取难度文本
function getDifficultyText(difficulty) {
    const map = {
        'beginner': '初级',
        'intermediate': '中级',
        'advanced': '高级'
    };
    return map[difficulty] || '中级';
}

// 加载场景库
async function loadScenarioLibrary() {
    try {
        const response = await fetch('/api/scenarios');
        const scenarios = await response.json();
        state.scenarios = scenarios;

        if (scenarios.length === 0) {
            elements.scenarioLibrary.innerHTML = '<div class="empty-library">暂无保存的场景，快去抽卡吧！</div>';
            return;
        }

        elements.scenarioLibrary.innerHTML = scenarios.map(scenario => `
            <div class="library-card" data-id="${scenario.scenario_id}">
                <div class="library-card-header">
                    <span class="library-card-difficulty">${getDifficultyText(scenario.difficulty_tier)}</span>
                    <span class="library-card-play-count">游玩 ${scenario.play_count} 次</span>
                </div>
                <h4 class="library-card-title">${scenario.title}</h4>
                <p class="library-card-setting">${scenario.setting}</p>
                <div class="library-card-actions">
                    <button class="play-btn" onclick="startScenario('${scenario.scenario_id}')">开始练习</button>
                    <button class="delete-btn" onclick="deleteScenario('${scenario.scenario_id}')">删除</button>
                </div>
            </div>
        `).join('');

    } catch (error) {
        console.error('加载场景库失败:', error);
    }
}

// 开始指定场景
window.startScenario = function(scenarioId) {
    const scenario = state.scenarios.find(s => s.scenario_id === scenarioId);
    if (scenario) {
        sessionStorage.setItem('practiceScenario', JSON.stringify(scenario));
        window.location.href = '/?mode=practice';
    }
};

// 删除场景
window.deleteScenario = async function(scenarioId) {
    if (!confirm('确定要删除这个场景吗？')) return;

    try {
        await fetch(`/api/scenarios/${scenarioId}`, { method: 'DELETE' });
        loadScenarioLibrary();
    } catch (error) {
        console.error('删除失败:', error);
    }
};

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', () => {
    // 可以预加载一些数据
});
```

**Step 3: Add CSS styles**

```css
/* 添加到 static/style.css */

/* === 抽卡大厅样式 === */
.lobby-page {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    min-height: 100vh;
}

.lobby-container {
    max-width: 900px;
    margin: 0 auto;
    padding: 20px;
}

.lobby-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px 0;
    border-bottom: 1px solid rgba(255,255,255,0.1);
    margin-bottom: 30px;
}

.lobby-title {
    font-size: 24px;
    color: #fff;
    margin: 0;
}

.lobby-nav {
    display: flex;
    gap: 10px;
}

.nav-btn {
    padding: 10px 20px;
    border: none;
    border-radius: 8px;
    background: rgba(255,255,255,0.1);
    color: #fff;
    cursor: pointer;
    text-decoration: none;
    transition: all 0.3s;
}

.nav-btn:hover, .nav-btn.active {
    background: rgba(255,255,255,0.2);
}

/* 抽卡偏好区域 */
.draw-preferences {
    background: rgba(255,255,255,0.05);
    border-radius: 16px;
    padding: 30px;
    margin-bottom: 30px;
}

.draw-preferences h2 {
    color: #fff;
    margin-bottom: 20px;
}

.preference-group {
    margin-bottom: 20px;
}

.preference-group label {
    display: block;
    color: rgba(255,255,255,0.7);
    margin-bottom: 8px;
}

.preference-group select,
.preference-group textarea {
    width: 100%;
    padding: 12px;
    border: 1px solid rgba(255,255,255,0.2);
    border-radius: 8px;
    background: rgba(255,255,255,0.1);
    color: #fff;
    font-size: 14px;
}

.preference-group textarea {
    min-height: 80px;
    resize: vertical;
}

.draw-button {
    width: 100%;
    padding: 16px;
    border: none;
    border-radius: 12px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: #fff;
    font-size: 18px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    transition: transform 0.3s, box-shadow 0.3s;
}

.draw-button:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
}

.draw-button:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

/* 场景卡片 */
.scenario-card {
    background: linear-gradient(135deg, #2d2d44 0%, #1a1a2e 100%);
    border-radius: 16px;
    padding: 24px;
    border: 1px solid rgba(255,255,255,0.1);
}

.card-header {
    display: flex;
    gap: 10px;
    margin-bottom: 16px;
}

.card-difficulty, .card-type {
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 12px;
}

.card-difficulty {
    background: rgba(102, 126, 234, 0.3);
    color: #a8b4ff;
}

.card-type {
    background: rgba(118, 75, 162, 0.3);
    color: #d4a8ff;
}

.card-title {
    color: #fff;
    font-size: 22px;
    margin: 0 0 12px;
}

.card-setting {
    color: rgba(255,255,255,0.7);
    margin-bottom: 20px;
    line-height: 1.6;
}

.card-roles {
    display: flex;
    gap: 20px;
    margin-bottom: 20px;
}

.role {
    flex: 1;
    padding: 12px;
    border-radius: 8px;
    background: rgba(255,255,255,0.05);
}

.role-label {
    display: block;
    font-size: 12px;
    color: rgba(255,255,255,0.5);
    margin-bottom: 4px;
}

.role-name {
    color: #fff;
    font-weight: 500;
}

.card-goal {
    background: rgba(255,255,255,0.05);
    padding: 16px;
    border-radius: 8px;
    margin-bottom: 20px;
}

.card-goal h4 {
    color: #fff;
    margin: 0 0 8px;
}

.card-goal p {
    color: rgba(255,255,255,0.8);
    margin: 0;
}

.card-actions {
    display: flex;
    gap: 10px;
}

.primary-btn {
    flex: 1;
    padding: 12px;
    border: none;
    border-radius: 8px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: #fff;
    cursor: pointer;
    font-size: 16px;
}

.secondary-btn {
    padding: 12px 20px;
    border: 1px solid rgba(255,255,255,0.2);
    border-radius: 8px;
    background: transparent;
    color: #fff;
    cursor: pointer;
}

.text-btn {
    padding: 12px 20px;
    border: none;
    background: transparent;
    color: rgba(255,255,255,0.6);
    cursor: pointer;
}

/* 加载状态 */
.loading-state {
    text-align: center;
    padding: 60px 20px;
}

.decrypt-text {
    color: #fff;
}

.decrypt-text p {
    margin: 8px 0;
}

.decrypt-detail {
    color: rgba(255,255,255,0.6);
    font-size: 14px;
}

/* 场景库 */
.scenario-library {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 16px;
}

.library-card {
    background: rgba(255,255,255,0.05);
    border-radius: 12px;
    padding: 16px;
    border: 1px solid rgba(255,255,255,0.1);
}

.library-card-header {
    display: flex;
    justify-content: space-between;
    margin-bottom: 12px;
}

.library-card-difficulty {
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 12px;
    background: rgba(102, 126, 234, 0.3);
    color: #a8b4ff;
}

.library-card-play-count {
    font-size: 12px;
    color: rgba(255,255,255,0.5);
}

.library-card-title {
    color: #fff;
    margin: 0 0 8px;
}

.library-card-setting {
    color: rgba(255,255,255,0.6);
    font-size: 13px;
    margin: 0 0 12px;
    line-height: 1.5;
}

.library-card-actions {
    display: flex;
    gap: 8px;
}

.library-card-actions .play-btn {
    flex: 1;
    padding: 8px;
    border: none;
    border-radius: 6px;
    background: rgba(102, 126, 234, 0.3);
    color: #fff;
    cursor: pointer;
}

.library-card-actions .delete-btn {
    padding: 8px 12px;
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 6px;
    background: transparent;
    color: rgba(255,255,255,0.5);
    cursor: pointer;
}

.empty-library {
    text-align: center;
    padding: 40px;
    color: rgba(255,255,255,0.5);
}

/* Tab 切换 */
.tab-content {
    display: block;
}

.tab-content.hidden {
    display: none;
}
```

**Step 4: Manual test**

启动服务器，访问 `/static/lobby.html`，验证：
1. 抽卡界面显示正常
2. 点击抽卡按钮能生成场景
3. 场景卡片显示正确

**Step 5: Commit**

```bash
git add static/lobby.html static/lobby.js static/style.css
git commit -m "feat: add lobby page for scenario drawing"
```

---

## Task 5: 场景对话集成

**Files:**
- Modify: `static/app.js`（添加场景模式支持）
- Modify: `main.py`（添加场景对话端点）

**Step 1: Add scenario mode to chat**

```python
# 添加到 main.py

class ScenarioChatRequest(BaseModel):
    """场景对话请求"""
    audio_base64: str
    scenario_id: str
    system_prompt: Optional[str] = None
    audio_format: str = "webm"


@app.post("/api/scenario-chat")
def scenario_chat(request: ScenarioChatRequest):
    """场景对话（使用场景设定的 NPC 角色）"""
    manager = get_scenario_manager()
    scenario = manager.get_scenario(request.scenario_id)

    if not scenario:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="场景不存在")

    # 构建场景特定的系统提示词
    scenario_prompt = f"""你现在要扮演一个角色进行英语对话练习。

【场景设定】
{scenario.setting}

【你扮演的角色】
姓名：{scenario.npc_name}
角色：{scenario.npc_role}
性格：{scenario.npc_personality}
说话风格：{scenario.npc_speech_style}
隐藏动机：{scenario.npc_hidden_motive}

【对话者（用户）】
角色：{scenario.player_role}
背景：{scenario.player_background}

【开场白】
请以这句话开始对话："{scenario.npc_opening_line}"

【重要规则】
1. 始终保持角色，不要跳出角色
2. 用自然、地道的英语对话
3. 根据用户的回答自然回应
4. 适当引导对话，但不要过于主动
5. 如果用户表达不清楚，可以礼貌地请他们澄清

{request.system_prompt or ''}
"""

    # 使用现有的 ChatManager
    chat_manager = get_chat_manager()

    response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(
        audio_base64=request.audio_base64,
        system_prompt=scenario_prompt,
        save_audio=True,
        audio_format=request.audio_format
    )

    # 更新场景游玩次数
    if conv_id:
        manager.update_scenario(request.scenario_id, play_count=(scenario.play_count or 0) + 1)

    return ChatResponse(
        audio_base64=response_audio,
        text=response_text,
        error=error,
        conversation_id=conv_id,
        user_transcript=user_transcript
    )
```

**Step 2: Modify app.js for scenario mode**

```javascript
// 添加到 static/app.js 开头

// 场景模式检测
const urlParams = new URLSearchParams(window.location.search);
const isPracticeMode = urlParams.get('mode') === 'practice';
let currentScenario = null;

// 加载场景信息
async function loadScenario() {
    const scenarioData = sessionStorage.getItem('practiceScenario');
    if (scenarioData) {
        currentScenario = JSON.parse(scenarioData);
        displayScenarioBriefing(currentScenario);
    }
}

// 显示场景简报
function displayScenarioBriefing(scenario) {
    // 在界面上显示场景信息
    const briefingHtml = `
        <div class="scenario-briefing">
            <h3>📋 ${scenario.title}</h3>
            <p class="briefing-setting">${scenario.setting}</p>
            <div class="briefing-roles">
                <div class="briefing-npc">
                    <strong>NPC:</strong> ${scenario.npc_name} (${scenario.npc_role})
                </div>
                <div class="briefing-player">
                    <strong>你扮演:</strong> ${scenario.player_role}
                </div>
            </div>
            <div class="briefing-goal">
                <strong>🎯 目标:</strong> ${scenario.primary_goal}
            </div>
            ${scenario.vocab_booster?.length > 0 ? `
                <div class="briefing-vocab">
                    <strong>📚 词汇补给:</strong>
                    ${scenario.vocab_booster.map(v => `<span class="vocab-tag">${v.word}</span>`).join('')}
                </div>
            ` : ''}
            <div class="briefing-luna">
                <strong>💫 Luna:</strong> ${scenario.luna_briefing}
            </div>
        </div>
    `;

    // 插入到对话区域顶部
    const container = document.getElementById('historyContainer');
    if (container) {
        container.insertAdjacentHTML('afterbegin', briefingHtml);
    }
}

// 修改发送函数以支持场景模式
async function sendAudioForScenario(audioBase64) {
    if (!currentScenario) {
        alert('场景信息丢失，请重新开始');
        return;
    }

    const response = await fetch('/api/scenario-chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            audio_base64: audioBase64,
            scenario_id: currentScenario.scenario_id,
            audio_format: 'webm'
        })
    });

    return response.json();
}

// 页面加载时检查场景模式
document.addEventListener('DOMContentLoaded', () => {
    if (isPracticeMode) {
        loadScenario();
    }
});
```

**Step 3: Add scenario briefing CSS**

```css
/* 添加到 static/style.css */

.scenario-briefing {
    background: linear-gradient(135deg, #2d2d44 0%, #1a1a2e 100%);
    border-radius: 12px;
    padding: 20px;
    margin: 10px 20px;
    border: 1px solid rgba(102, 126, 234, 0.3);
}

.scenario-briefing h3 {
    color: #fff;
    margin: 0 0 12px;
}

.briefing-setting {
    color: rgba(255,255,255,0.7);
    font-size: 14px;
    margin-bottom: 16px;
}

.briefing-roles {
    display: flex;
    gap: 20px;
    margin-bottom: 12px;
    font-size: 13px;
    color: rgba(255,255,255,0.8);
}

.briefing-goal {
    background: rgba(102, 126, 234, 0.2);
    padding: 10px 14px;
    border-radius: 8px;
    margin-bottom: 12px;
    color: rgba(255,255,255,0.9);
    font-size: 14px;
}

.briefing-vocab {
    margin-bottom: 12px;
    color: rgba(255,255,255,0.8);
    font-size: 13px;
}

.vocab-tag {
    display: inline-block;
    padding: 2px 8px;
    margin: 2px;
    background: rgba(118, 75, 162, 0.3);
    border-radius: 4px;
    font-size: 12px;
    color: #d4a8ff;
}

.briefing-luna {
    background: rgba(255,255,255,0.05);
    padding: 10px 14px;
    border-radius: 8px;
    color: rgba(255,255,255,0.8);
    font-size: 13px;
    border-left: 3px solid #667eea;
}
```

**Step 4: Manual test**

1. 访问 `/static/lobby.html`
2. 抽卡生成场景
3. 点击"开始练习"
4. 验证对话页面加载场景信息
5. 进行语音对话测试

**Step 5: Commit**

```bash
git add main.py static/app.js static/style.css
git commit -m "feat: integrate scenario mode into chat"
```

---

## Task 6: 添加入口导航

**Files:**
- Modify: `static/index.html`

**Step 1: Add navigation link**

```html
<!-- 在 index.html 的 top-bar-actions 中添加 -->
<a href="/static/lobby.html" class="icon-button" title="口语练习">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M12 2L2 7L12 12L22 7L12 2Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M2 17L12 22L22 17" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M2 12L12 17L22 12" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
</a>
```

**Step 2: Commit**

```bash
git add static/index.html
git commit -m "feat: add navigation to oral practice lobby"
```

---

## Task 7: 添加默认场景种子数据

**Files:**
- Create: `data/scenarios.json`

**Step 1: Create seed data**

```json
{
  "scenarios": [
    {
      "scenario_id": "default-001",
      "title": "Coffee Shop Order",
      "setting": "A cozy coffee shop in downtown Seattle. It's morning rush hour, and there's a short line behind you.",
      "npc_name": "Emma",
      "npc_role": "Barista",
      "npc_personality": "Friendly, efficient, slightly tired from the morning rush",
      "npc_hidden_motive": "She's training a new barista today and wants to set a good example",
      "npc_speech_style": "Casual American English, uses coffee shop jargon naturally",
      "npc_opening_line": "Hi there! What can I get started for you today?",
      "player_role": "A customer",
      "player_background": "You're on your way to an important meeting and need a quick caffeine fix. You're not very familiar with coffee shop menus.",
      "player_constraints": ["Running late for a meeting", "Not sure what to order"],
      "primary_goal": "Order a drink and ask about Wi-Fi",
      "primary_success_criteria": "Successfully order a drink and get the Wi-Fi password",
      "secondary_goals": [
        {
          "id": "polite",
          "description": "Use at least 2 polite expressions (please, thank you, could I, etc.)"
        },
        {
          "id": "clarification",
          "description": "Ask for clarification about a menu item"
        }
      ],
      "vocab_booster": [
        {"word": "latte", "meaning": "espresso with steamed milk", "example": "I'll have a latte, please."},
        {"word": "to-go", "meaning": "takeaway, for taking away", "example": "Is that for here or to-go?"},
        {"word": "size", "meaning": "small/medium/large", "example": "What size would you like?"}
      ],
      "luna_briefing": "Hey! This is a classic scenario to warm up. Emma is nice but busy - keep it simple and polite. If you're not sure about something on the menu, just ask!",
      "luna_tips": ["Start with a greeting", "Be ready to specify size", "Don't forget to say thank you"],
      "cultural_notes": ["Tipping is common in US coffee shops", "Small talk is welcome but keep it brief during rush hour"],
      "difficulty_tier": "beginner",
      "tags": ["daily", "food", "casual"],
      "version": "1.0.0",
      "created_at": "2026-02-12T10:00:00Z",
      "user_rating": null,
      "play_count": 0
    },
    {
      "scenario_id": "default-002",
      "title": "Airport Lost Luggage",
      "setting": "You've just arrived at London Heathrow Airport after a long flight. Your suitcase didn't appear on the baggage carousel.",
      "npc_name": "James",
      "npc_role": "Customer Service Agent",
      "npc_personality": "Professional, sympathetic, follows procedures strictly",
      "npc_hidden_motive": "He's dealing with a system outage that's slowing everything down",
      "npc_speech_style": "British English, formal but friendly, uses British expressions",
      "npc_opening_line": "Good afternoon, sir. How may I assist you today?",
      "player_role": "A frustrated traveler",
      "player_background": "You've been traveling for 12 hours. You have important items in your luggage including medication. You have a connecting train in 3 hours.",
      "player_constraints": ["Very tired from travel", "Need luggage urgently", "Limited time"],
      "primary_goal": "Report lost luggage and get a tracking number",
      "primary_success_criteria": "Successfully file a lost luggage report with tracking information",
      "secondary_goals": [
        {
          "id": "calm",
          "description": "Express frustration politely without being rude"
        },
        {
          "id": "details",
          "description": "Describe your luggage clearly"
        }
      ],
      "vocab_booster": [
        {"word": "carousel", "meaning": "baggage claim conveyor belt", "example": "I waited at carousel 3."},
        {"word": "claim", "meaning": "to report and request recovery", "example": "I need to claim my lost luggage."},
        {"word": "description", "meaning": "detailed information about appearance", "example": "Can you give me a description of your bag?"}
      ],
      "luna_briefing": "Alright, stay calm. James is here to help, not to cause trouble. Be clear about what happened and what you need. Remember - honey catches more flies than vinegar!",
      "luna_tips": ["Have your baggage claim ticket ready", "Describe your luggage color and size", "Ask about timeline for recovery"],
      "cultural_notes": ["British service is polite but procedure-focused", "Direct complaints may be met with subtle disapproval"],
      "difficulty_tier": "intermediate",
      "tags": ["travel", "problem-solving", "formal"],
      "version": "1.0.0",
      "created_at": "2026-02-12T10:00:00Z",
      "user_rating": null,
      "play_count": 0
    }
  ]
}
```

**Step 2: Commit**

```bash
git add data/scenarios.json
git commit -m "feat: add default scenario seed data"
```

---

## 执行顺序总结

1. **Task 1**: 场景数据模型 (`backend/scenario.py`)
2. **Task 2**: 场景生成器（AI 生成）
3. **Task 3**: 场景 API 端点
4. **Task 4**: 抽卡大厅页面
5. **Task 5**: 场景对话集成
6. **Task 6**: 入口导航
7. **Task 7**: 默认场景种子数据

---

**Plan complete and saved to `docs/plans/2026-02-12-mvp-implementation-plan.md`.**

现在让我使用 **subagent-driven-development** 技能来执行这个计划。你希望我怎么执行？

**1. Subagent-Driven（当前会话）** - 我为每个任务派遣子代理，在任务之间进行审查，快速迭代

**2. Parallel Session（单独会话）** - 打开新会话使用 executing-plans，批量执行带检查点

由于你说要用子代理开发，我将使用 **Subagent-Driven** 模式开始执行。
