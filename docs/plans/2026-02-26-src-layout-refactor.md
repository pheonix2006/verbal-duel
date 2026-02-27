# Voice Chat 项目重构实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将 Voice Chat 项目从扁平结构重构为分层式 src 布局，提高代码质量和可维护性。

**Architecture:** 采用四层架构：core（核心）、models（模型）、services（服务）、api（路由）。通过分层解耦，实现单一职责和依赖倒置。

**Tech Stack:** FastAPI, Pydantic, SQLAlchemy, pytest

---

## ⚠️ TDD 严格执行原则

**重构前必须：**
1. 运行 `uv run pytest tests/ -v` 确认所有测试通过
2. 记录测试覆盖率基线
3. 对于没有测试覆盖的模块，**必须先补充测试再迁移**

**每个迁移步骤必须：**
1. **先写/更新测试** → 确保测试针对新路径
2. **运行测试（失败）** → 确认测试正确指向新代码
3. **迁移代码** → 保持功能不变
4. **运行测试（通过）** → 确认功能正常
5. **Commit** → 原子提交

**禁止：**
- 跳过测试直接迁移
- 在测试不通过的情况下继续下一步
- 删除任何现有测试

---

## 前置准备

### Task 0.1: 建立测试基线（关键！）

**Files:**
- Create: `docs/test-baseline.md`

**Step 1: 运行全部测试，记录基线**

Run: `uv run pytest tests/ -v --tb=short 2>&1 | tee docs/test-baseline.md`
Expected: 全部 PASS

**Step 2: 记录测试数量和状态**

在 `docs/test-baseline.md` 开头添加：
```markdown
# 测试基线

日期: 2026-02-26
总测试数: [填写]
通过: [填写]
失败: [填写]
```

**Step 3: 如果有失败的测试，必须先修复**

**禁止在有失败测试的情况下开始重构！**

**Step 4: Commit**

```bash
git add docs/test-baseline.md
git commit -m "docs: 记录重构前测试基线"
```

### Task 0.2: 补充缺失的测试覆盖

**Files:**
- Check: 每个模块的测试覆盖

**Step 1: 检查测试覆盖**

Run: `uv run pytest tests/ --collect-only | grep "test_" | wc -l`
Expected: 确认测试数量

**Step 2: 识别无测试覆盖的模块**

检查 backend/ 下每个模块是否有对应测试：

| 模块 | 测试文件 | 状态 |
|------|----------|------|
| config.py | test_config.py | ✅/❌ |
| database.py | test_database.py | ✅/❌ |
| chat.py | test_chat.py | ✅/❌ |
| audio.py | test_audio.py | ✅/❌ |
| scenario.py | test_scenario*.py | ✅/❌ |
| luna.py | test_luna.py | ✅/❌ |
| shadow_evaluator.py | test_shadow_evaluator.py | ✅/❌ |
| gallery.py | test_gallery*.py | ✅/❌ |
| report_generator.py | test_report_generator.py | ✅/❌ |

**Step 3: 为缺失测试的模块补充基本测试**

如果某个模块没有测试，必须创建基本测试：

```python
# tests/test_xxx.py
"""测试 xxx 模块"""

def test_module_import():
    """测试模块可以正常导入"""
    from backend.xxx import XxxManager
    assert XxxManager is not None
```

**Step 4: Commit**

```bash
git add tests/
git commit -m "test: 补充缺失的测试覆盖"
```

### Task 0.3: 创建功能分支和目录结构

**Files:**
- Create: `src/voice_chat/__init__.py`
- Create: `src/voice_chat/core/__init__.py`
- Create: `src/voice_chat/models/__init__.py`
- Create: `src/voice_chat/services/__init__.py`
- Create: `src/voice_chat/api/__init__.py`

**Step 1: 创建功能分支**

```bash
git checkout -b refactor/src-layout
```

**Step 2: 创建 src 目录结构**

```bash
mkdir -p src/voice_chat/core
mkdir -p src/voice_chat/models
mkdir -p src/voice_chat/services
mkdir -p src/voice_chat/api
```

**Step 3: 创建 __init__.py 文件**

```bash
touch src/voice_chat/__init__.py
touch src/voice_chat/core/__init__.py
touch src/voice_chat/models/__init__.py
touch src/voice_chat/services/__init__.py
touch src/voice_chat/api/__init__.py
```

**Step 4: 更新 pyproject.toml 添加包路径**

在 `[project]` 部分添加：

```toml
[project]
name = "voice-chat"
version = "0.1.0"
# ... 现有配置 ...

[tool.setuptools.packages.find]
where = ["src"]
```

**Step 5: 验证目录结构**

Run: `ls -la src/voice_chat/`
Expected: 显示 core, models, services, api 目录

**Step 6: Commit**

```bash
git add src/ pyproject.toml
git commit -m "chore: 创建 src 布局目录结构"
```

---

## Phase 1: Core 层迁移

### Task 1.1: 迁移 config.py 到 core/

**Files:**
- Create: `src/voice_chat/core/config.py`
- Create: `tests/test_core_config.py` (TDD: 先写测试)
- Modify: `tests/test_config.py` (保留原测试作为对比)
- Delete: `backend/config.py` (迁移完成后)

**Step 1: 读取原 config.py 并理解功能**

```bash
cat backend/config.py
```

**Step 2: [TDD] 先为新路径写测试**

创建 `tests/test_core_config.py`：

```python
"""测试 core/config.py"""

import pytest


def test_config_import():
    """测试配置模块可以从新路径导入"""
    from src.voice_chat.core.config import get_config, reset_config, Config
    assert get_config is not None
    assert reset_config is not None
    assert Config is not None


def test_config_get_config():
    """测试获取配置"""
    from src.voice_chat.core.config import get_config
    config = get_config()
    assert config is not None
    assert hasattr(config, 'model')


def test_config_singleton():
    """测试配置单例"""
    from src.voice_chat.core.config import get_config, reset_config
    reset_config()
    config1 = get_config()
    config2 = get_config()
    assert config1 is config2
```

**Step 3: [TDD] 运行测试，确认失败**

Run: `uv run pytest tests/test_core_config.py -v`
Expected: FAIL (ModuleNotFoundError: No module named 'src.voice_chat')

**Step 4: 创建 core/config.py**

复制 `backend/config.py` 内容到 `src/voice_chat/core/config.py`，修改导入路径为绝对导入。

**Step 5: [TDD] 运行测试，确认通过**

Run: `uv run pytest tests/test_core_config.py -v`
Expected: PASS

**Step 6: 运行原测试，确保双轨运行**

Run: `uv run pytest tests/test_config.py -v`
Expected: PASS（原路径仍可用）

**Step 7: 更新 core/__init__.py**

```python
"""核心模块"""

from .config import get_config, reset_config, Config

__all__ = ["get_config", "reset_config", "Config"]
```

**Step 8: [TDD] 运行全部测试，确保无回归**

Run: `uv run pytest tests/ -v`
Expected: 全部 PASS

**Step 9: Commit（保留原文件作为过渡）**

```bash
git add src/voice_chat/core/config.py src/voice_chat/core/__init__.py tests/test_core_config.py
git commit -m "refactor(core): 迁移 config.py 到 core 层（保留原文件）"
```

**Step 10: 后续清理（Phase 7 统一处理）**

暂时保留 `backend/config.py`，等所有模块迁移完成后再删除。

### Task 1.2: 迁移 database.py 到 core/

**Files:**
- Create: `src/voice_chat/core/database.py`
- Create: `tests/test_core_database.py` (TDD: 先写测试)
- Modify: `tests/test_database.py` (保留原测试)

**Step 1: 读取原 database.py**

```bash
cat backend/database.py
```

**Step 2: [TDD] 先为新路径写测试**

创建 `tests/test_core_database.py`：

```python
"""测试 core/database.py"""

import pytest


def test_database_import():
    """测试数据库模块可以从新路径导入"""
    from src.voice_chat.core.database import init_db, get_session, Conversation, Message
    assert init_db is not None
    assert get_session is not None


def test_database_init():
    """测试数据库初始化"""
    from src.voice_chat.core.database import init_db
    init_db(":memory:")  # 使用内存数据库测试
```

**Step 3: [TDD] 运行测试，确认失败**

Run: `uv run pytest tests/test_core_database.py -v`
Expected: FAIL (ModuleNotFoundError)

**Step 4: 创建 core/database.py**

复制内容，更新导入：
- `from backend.config` → `from .config`

**Step 5: [TDD] 运行测试，确认通过**

Run: `uv run pytest tests/test_core_database.py -v`
Expected: PASS

**Step 6: 运行原测试**

Run: `uv run pytest tests/test_database.py -v`
Expected: PASS

**Step 7: 更新 core/__init__.py**

```python
"""核心模块"""

from .config import get_config, reset_config, Config
from .database import init_db, get_session, create_conversation, get_conversation, Conversation, Message

__all__ = [
    "get_config", "reset_config", "Config",
    "init_db", "get_session", "create_conversation", "get_conversation",
    "Conversation", "Message"
]
```

**Step 8: [TDD] 运行全部测试**

Run: `uv run pytest tests/ -v`
Expected: 全部 PASS

**Step 9: Commit**

```bash
git add src/voice_chat/core/database.py src/voice_chat/core/__init__.py tests/test_core_database.py
git commit -m "refactor(core): 迁移 database.py 到 core 层"
```

### Task 1.3: 创建 exceptions.py

**Files:**
- Create: `src/voice_chat/core/exceptions.py`

**Step 1: 创建 exceptions.py**

```python
"""自定义异常"""

class VoiceChatError(Exception):
    """基础异常类"""
    pass


class ConfigError(VoiceChatError):
    """配置错误"""
    pass


class AudioConversionError(VoiceChatError):
    """音频转换错误"""
    pass


class ScenarioNotFoundError(VoiceChatError):
    """场景不存在"""
    def __init__(self, scenario_id: str):
        self.scenario_id = scenario_id
        super().__init__(f"场景不存在: {scenario_id}")


class ConversationNotFoundError(VoiceChatError):
    """会话不存在"""
    def __init__(self, conversation_id: str):
        self.conversation_id = conversation_id
        super().__init__(f"会话不存在: {conversation_id}")


class PhraseNotFoundError(VoiceChatError):
    """词汇不存在"""
    def __init__(self, entry_id: str):
        self.entry_id = entry_id
        super().__init__(f"词汇不存在: {entry_id}")
```

**Step 2: 更新 core/__init__.py**

添加异常导出。

**Step 3: Commit**

```bash
git add src/voice_chat/core/exceptions.py src/voice_chat/core/__init__.py
git commit -m "feat(core): 添加自定义异常类"
```

### Task 1.4: 创建 constants.py

**Files:**
- Create: `src/voice_chat/core/constants.py`

**Step 1: 创建 constants.py**

```python
"""常量定义"""

from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent

# 目录路径
STATIC_DIR = PROJECT_ROOT / "static"
DATA_DIR = PROJECT_ROOT / "data"

# 服务器配置
DEFAULT_PORT = 8002
DEFAULT_HOST = "0.0.0.0"

# 音频配置
SUPPORTED_AUDIO_FORMATS = ["webm", "wav", "mp3", "ogg"]
DEFAULT_AUDIO_FORMAT = "wav"

# 日志格式
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

**Step 2: Commit**

```bash
git add src/voice_chat/core/constants.py src/voice_chat/core/__init__.py
git commit -m "feat(core): 添加常量定义"
```

---

## Phase 2: Models 层创建

### Task 2.1: 创建 models/chat.py

**Files:**
- Create: `src/voice_chat/models/chat.py`

**Step 1: 提取 ChatRequest 等模型**

从 `main.py` L67-133 提取以下模型：

```python
"""聊天相关模型"""

from typing import Optional, List
from pydantic import BaseModel


class ChatRequest(BaseModel):
    """聊天请求模型"""
    audio: str  # base64 编码的音频
    format: str = "webm"  # 音频格式
    system_prompt: Optional[str] = None  # 可选的系统提示词
    conversation_id: Optional[str] = None  # 可选的会话 ID


class ChatResponse(BaseModel):
    """聊天响应模型"""
    audio: Optional[str] = None  # base64 编码的响应音频
    text: Optional[str] = None  # 响应文字
    user_transcript: Optional[str] = None  # 用户音频的转录文字
    format: str = "wav"  # 音频格式
    error: Optional[str] = None  # 错误信息
    shadow_evaluation: Optional[dict] = None  # Shadow Evaluator 评估结果


class HistoryItem(BaseModel):
    """历史记录项模型"""
    role: str
    content: str


class ExportData(BaseModel):
    """导出数据模型"""
    conversations: List[HistoryItem]
    export_time: str
    model: str
    total_messages: int
```

**Step 2: Commit**

```bash
git add src/voice_chat/models/chat.py
git commit -m "refactor(models): 添加聊天模型"
```

### Task 2.2: 创建 models/conversation.py

**Files:**
- Create: `src/voice_chat/models/conversation.py`

**Step 1: 提取会话相关模型**

从 `main.py` L75-109 提取：

```python
"""会话相关模型"""

from typing import Optional, List
from pydantic import BaseModel


class ConversationCreate(BaseModel):
    """创建会话请求模型"""
    title: Optional[str] = None
    system_prompt: Optional[str] = None


class ConversationUpdate(BaseModel):
    """更新会话请求模型"""
    title: str


class ConversationResponse(BaseModel):
    """会话响应模型"""
    id: str
    title: Optional[str] = None
    system_prompt: Optional[str] = None
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    """消息响应模型"""
    id: str
    conversation_id: str
    role: str
    content: Optional[str] = None
    audio_path: Optional[str] = None
    created_at: str


class ConversationDetail(BaseModel):
    """会话详情响应模型"""
    conversation: ConversationResponse
    messages: List[MessageResponse]
```

**Step 2: Commit**

```bash
git add src/voice_chat/models/conversation.py
git commit -m "refactor(models): 添加会话模型"
```

### Task 2.3: 创建 models/scenario.py

**Files:**
- Create: `src/voice_chat/models/scenario.py`

**Step 1: 提取场景相关模型**

从 `main.py` L135-189 提取：

```python
"""场景相关模型"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ScenarioGenerateRequest(BaseModel):
    """场景生成请求"""
    preference: str = ""
    difficulty: str = "intermediate"
    scenario_type: str = "daily"


class ScenarioChatRequest(BaseModel):
    """场景对话请求"""
    audio_base64: str
    scenario_id: str
    system_prompt: Optional[str] = None
    audio_format: str = "webm"


class ScenarioSaveRequest(BaseModel):
    """场景保存请求模型"""
    model_config = {"extra": "allow"}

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
    secondary_goals: Any = None
    hidden_goal: Optional[dict] = None
    vocab_booster: Any = None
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

**Step 2: Commit**

```bash
git add src/voice_chat/models/scenario.py
git commit -m "refactor(models): 添加场景模型"
```

### Task 2.4-2.7: 创建其他模型文件

按照相同模式创建：
- `models/luna.py` - LunaFeedbackRequest, NotebookEntryRequest
- `models/gallery.py` - PhraseRequest, PhraseUpdateRequest
- `models/shadow.py` - ShadowAnalysisRequest, HUDFeedback 等
- `models/report.py` - ReportGenerateRequest, ReportResponse

每个文件创建后单独 commit。

### Task 2.8: 更新 models/__init__.py

**Files:**
- Modify: `src/voice_chat/models/__init__.py`

**Step 1: 添加统一导出**

```python
"""Pydantic 模型"""

from .chat import ChatRequest, ChatResponse, HistoryItem, ExportData
from .conversation import (
    ConversationCreate, ConversationUpdate,
    ConversationResponse, MessageResponse, ConversationDetail
)
from .scenario import ScenarioGenerateRequest, ScenarioChatRequest, ScenarioSaveRequest
from .luna import LunaFeedbackRequest, NotebookEntryRequest
from .gallery import PhraseRequest, PhraseUpdateRequest
from .shadow import (
    ShadowAnalysisRequest, ShadowAnalysisResponse,
    ShadowFeedbackRequest, ShadowFeedbackResponse,
    HUDPositiveFeedback, HUDCorrection, HUDFeedback
)
from .report import ReportGenerateRequest, ReportResponse

__all__ = [
    # Chat
    "ChatRequest", "ChatResponse", "HistoryItem", "ExportData",
    # Conversation
    "ConversationCreate", "ConversationUpdate",
    "ConversationResponse", "MessageResponse", "ConversationDetail",
    # Scenario
    "ScenarioGenerateRequest", "ScenarioChatRequest", "ScenarioSaveRequest",
    # Luna
    "LunaFeedbackRequest", "NotebookEntryRequest",
    # Gallery
    "PhraseRequest", "PhraseUpdateRequest",
    # Shadow
    "ShadowAnalysisRequest", "ShadowAnalysisResponse",
    "ShadowFeedbackRequest", "ShadowFeedbackResponse",
    "HUDPositiveFeedback", "HUDCorrection", "HUDFeedback",
    # Report
    "ReportGenerateRequest", "ReportResponse",
]
```

**Step 2: 验证导入**

Run: `uv run python -c "from src.voice_chat.models import ChatRequest; print('OK')"`
Expected: `OK`

**Step 3: Commit**

```bash
git add src/voice_chat/models/__init__.py
git commit -m "refactor(models): 添加统一导出"
```

---

## Phase 3: Services 层迁移

### Task 3.1: 迁移 audio.py

**Files:**
- Create: `src/voice_chat/services/audio.py`
- Modify: `tests/test_audio.py`

**Step 1: 复制 backend/audio.py 到 services/**

更新导入路径，使用 core 层的 config。

**Step 2: 运行测试**

Run: `uv run pytest tests/test_audio.py -v`
Expected: PASS

**Step 3: Commit**

```bash
git add src/voice_chat/services/audio.py tests/test_audio.py
git commit -m "refactor(services): 迁移 audio.py"
```

### Task 3.2-3.7: 迁移其他服务

按相同模式迁移：
- `services/chat.py` - ChatManager
- `services/transcription.py` - TranscriptionService
- `services/scenario.py` - Scenario, ScenarioManager, ScenarioGenerator
- `services/luna.py` - LunaManager
- `services/shadow_evaluator.py` - ShadowEvaluator
- `services/gallery.py` - CollectionManager
- `services/report_generator.py` - ReportGenerator

每个服务迁移后运行相关测试并 commit。

### Task 3.8: 更新 services/__init__.py

```python
"""服务层"""

from .audio import get_audio_processor, reset_audio_processor, AudioProcessor
from .chat import get_chat_manager, reset_chat_manager, ChatManager
from .scenario import get_scenario_manager, Scenario, ScenarioManager, ScenarioGenerator
from .luna import get_luna_manager, LunaManager
from .shadow_evaluator import get_shadow_evaluator, reset_shadow_evaluator, ShadowEvaluator
from .gallery import get_collection_manager, reset_collection_manager, CollectionManager
from .report_generator import get_report_generator, reset_report_generator, ReportGenerator

__all__ = [
    "get_audio_processor", "reset_audio_processor", "AudioProcessor",
    "get_chat_manager", "reset_chat_manager", "ChatManager",
    "get_scenario_manager", "Scenario", "ScenarioManager", "ScenarioGenerator",
    "get_luna_manager", "LunaManager",
    "get_shadow_evaluator", "reset_shadow_evaluator", "ShadowEvaluator",
    "get_collection_manager", "reset_collection_manager", "CollectionManager",
    "get_report_generator", "reset_report_generator", "ReportGenerator",
]
```

---

## Phase 4: API 层创建

### Task 4.1: 创建 api/chat.py

**Files:**
- Create: `src/voice_chat/api/chat.py`

**Step 1: 提取聊天路由**

从 `main.py` 提取 `/chat`, `/history`, `/clear`, `/export` 路由：

```python
"""聊天 API 路由"""

from fastapi import APIRouter
from ..models import ChatRequest, ChatResponse, HistoryItem, ExportData
from ..services import get_chat_manager, get_audio_processor

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """聊天接口"""
    # 实现代码...


@router.get("/history", response_model=list[HistoryItem])
async def get_history(conversation_id: str | None = None):
    """获取对话历史"""
    # 实现代码...


@router.post("/clear")
async def clear_history():
    """清空对话历史"""
    # 实现代码...


@router.get("/export", response_model=ExportData)
async def export_history():
    """导出对话历史"""
    # 实现代码...
```

**Step 2: Commit**

```bash
git add src/voice_chat/api/chat.py
git commit -m "refactor(api): 添加聊天路由"
```

### Task 4.2-4.8: 创建其他 API 路由

按相同模式创建：
- `api/conversation.py` - /conversations/*
- `api/scenario.py` - /api/scenarios/*
- `api/luna.py` - /api/luna/*
- `api/shadow.py` - /api/shadow/*
- `api/gallery.py` - /api/phrases/*
- `api/report.py` - /api/reports/*
- `api/system.py` - /config, /health, /reset-*
- `api/pages.py` - /, /lobby, /gallery

### Task 4.9: 创建 api/router.py

**Files:**
- Create: `src/voice_chat/api/router.py`

**Step 1: 聚合所有路由**

```python
"""主路由聚合"""

from fastapi import APIRouter
from . import chat, conversation, scenario, luna, shadow, gallery, report, system, pages

router = APIRouter()

# 聊天相关
router.include_router(chat.router, tags=["chat"])

# 会话管理
router.include_router(conversation.router, prefix="/conversations", tags=["conversations"])

# 场景
router.include_router(scenario.router, prefix="/api/scenarios", tags=["scenarios"])

# Luna
router.include_router(luna.router, prefix="/api/luna", tags=["luna"])

# Shadow Evaluator
router.include_router(shadow.router, prefix="/api/shadow", tags=["shadow"])

# 图鉴
router.include_router(gallery.router, prefix="/api/phrases", tags=["gallery"])

# 报告
router.include_router(report.router, prefix="/api/reports", tags=["reports"])

# 系统配置
router.include_router(system.router, tags=["system"])

# 页面
router.include_router(pages.router, tags=["pages"])
```

**Step 2: Commit**

```bash
git add src/voice_chat/api/router.py src/voice_chat/api/__init__.py
git commit -m "refactor(api): 添加主路由聚合"
```

---

## Phase 5: 主入口重构

### Task 5.1: 创建新的 main.py

**Files:**
- Create: `src/voice_chat/main.py`

**Step 1: 创建精简版 main.py**

```python
"""FastAPI 应用入口"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.router import router
from .core.config import get_config
from .core.constants import STATIC_DIR, DATA_DIR, LOG_FORMAT


# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler("debug.log", encoding="utf-8"),
        logging.StreamHandler()
    ],
    force=True
)
logger = logging.getLogger(__name__)

# 降低第三方库日志级别
for lib in ["openai", "httpcore", "httpx", "urllib3"]:
    logging.getLogger(lib).setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    logger.info("应用启动")
    yield
    # 关闭时清理
    logger.info("应用关闭")


# 创建应用
app = FastAPI(
    title="Voice Chat",
    description="基于 gpt-audio-mini 的语音对话 Web 应用",
    version="0.1.0",
    lifespan=lifespan
)

# 挂载静态文件
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

if DATA_DIR.exists():
    app.mount("/data", StaticFiles(directory=str(DATA_DIR)), name="data")

# 注册路由
app.include_router(router)


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.exception("未处理的异常")
    return JSONResponse(
        status_code=500,
        content={"error": "内部服务器错误", "detail": str(exc)}
    )
```

**Step 2: Commit**

```bash
git add src/voice_chat/main.py
git commit -m "refactor: 创建精简版 main.py"
```

### Task 5.2: 更新根目录 main.py

**Files:**
- Modify: `main.py` (根目录)

**Step 1: 简化根入口**

```python
"""项目入口"""

from src.voice_chat.main import app, main

if __name__ == "__main__":
    main()
```

**Step 2: Commit**

```bash
git add main.py
git commit -m "refactor: 简化根入口文件"
```

---

## Phase 6: 静态资源重组

### Task 6.1: 重组 static 目录

**Files:**
- Move: `static/*.html` → `static/html/`
- Move: `static/*.js` → `static/js/`
- Move: `static/*.css` → `static/css/`

**Step 1: 创建子目录**

```bash
mkdir -p static/html static/js static/css
```

**Step 2: 移动 HTML 文件**

```bash
mv static/*.html static/html/
```

**Step 3: 移动 JS 文件**

```bash
mv static/*.js static/js/
```

**Step 4: 移动 CSS 文件**

```bash
mv static/*.css static/css/
```

**Step 5: 更新 HTML 中的引用路径**

在所有 HTML 文件中更新 CSS/JS 路径。

**Step 6: 更新 api/pages.py 中的路径**

更新静态文件路径引用。

**Step 7: Commit**

```bash
git add static/
git commit -m "refactor(static): 按类型重组静态资源"
```

---

## Phase 7: 清理和验证

### Task 7.1: 删除旧的 backend 目录

**Step 1: 运行全部测试**

Run: `uv run pytest tests/ -v`
Expected: 全部 PASS

**Step 2: 删除 backend 目录**

```bash
rm -rf backend/
```

**Step 3: Commit**

```bash
git add -A
git commit -m "refactor: 删除旧的 backend 目录"
```

### Task 7.2: 清理临时文件

**Step 1: 删除临时文件**

```bash
rm -f *.log *.png
rm -rf __pycache__ .pytest_cache
rm -rf static/test-*.html static/test-*.wav
rm -rf test_wav/ test_e2e_screenshots/
```

**Step 2: 更新 .gitignore**

添加：
```
# 临时文件
*.log
*.png
__pycache__/
.pytest_cache/
test_wav/
test_e2e_screenshots/
```

**Step 3: Commit**

```bash
git add .gitignore
git add -A
git commit -m "chore: 清理临时文件"
```

### Task 7.3: 最终验证

**Step 1: 运行全部测试**

Run: `uv run pytest tests/ -v`
Expected: 全部 PASS

**Step 2: 启动服务验证**

Run: `uv run python main.py`
Expected: 服务正常启动，访问 http://localhost:8002 正常

**Step 3: 验证 API 端点**

Run: `curl http://localhost:8002/health`
Expected: `{"status": "healthy", ...}`

### Task 7.4: 合并到主分支

**Step 1: 推送分支**

```bash
git push origin refactor/src-layout
```

**Step 2: 创建 PR 或直接合并**

```bash
git checkout main
git merge refactor/src-layout
git push origin main
```

---

## 任务依赖关系

```
Task 0 (目录结构)
  ├──→ Phase 1 (Core 层)
  │     ├── Task 1.1 (config)
  │     ├── Task 1.2 (database) → 依赖 1.1
  │     ├── Task 1.3 (exceptions)
  │     └── Task 1.4 (constants)
  │
  ├──→ Phase 2 (Models 层) → 依赖 Phase 1
  │     ├── Task 2.1-2.7 (各模型文件，可并行)
  │     └── Task 2.8 (__init__.py) → 依赖 2.1-2.7
  │
  ├──→ Phase 3 (Services 层) → 依赖 Phase 1, 2
  │     ├── Task 3.1-3.7 (各服务，可并行)
  │     └── Task 3.8 (__init__.py) → 依赖 3.1-3.7
  │
  ├──→ Phase 4 (API 层) → 依赖 Phase 1, 2, 3
  │     ├── Task 4.1-4.8 (各路由，可并行)
  │     └── Task 4.9 (router.py) → 依赖 4.1-4.8
  │
  ├──→ Phase 5 (主入口) → 依赖 Phase 4
  │     ├── Task 5.1 (新 main.py)
  │     └── Task 5.2 (根 main.py) → 依赖 5.1
  │
  ├──→ Phase 6 (静态资源) → 独立
  │
  └──→ Phase 7 (清理验证) → 依赖 Phase 1-6
```

## 并行执行建议

以下任务可以并行执行（使用 subagent-driven-development）：

1. **Phase 2 模型文件**: Task 2.1-2.7 可以并行创建
2. **Phase 3 服务迁移**: Task 3.1-3.7 可以并行迁移
3. **Phase 4 API 路由**: Task 4.1-4.8 可以并行创建
