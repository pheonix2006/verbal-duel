# Voice Chat 项目重构设计文档

## 概述

将 Voice Chat 项目从当前扁平结构重构为分层式 src 布局，提高代码质量和可维护性。

## 设计决策

| 决策点 | 选择 |
|--------|------|
| 布局风格 | 分层式 src 布局 |
| main.py 拆分 | 完全拆分（模型 + 路由） |
| 测试结构 | 保持扁平，整理命名 |
| 前端资源 | 按类型分离（html/js/css） |

## 目标目录结构

```
E:\Project\English\
├── src/
│   └── voice_chat/             # Python 主包
│       ├── __init__.py
│       ├── main.py             # 应用入口（精简版，~100行）
│       │
│       ├── core/               # 核心层
│       │   ├── __init__.py
│       │   ├── config.py       # 配置管理
│       │   ├── database.py     # 数据库模型
│       │   ├── exceptions.py   # 自定义异常
│       │   └── constants.py    # 常量定义
│       │
│       ├── models/             # Pydantic 模型
│       │   ├── __init__.py
│       │   ├── chat.py
│       │   ├── conversation.py
│       │   ├── scenario.py
│       │   ├── luna.py
│       │   ├── gallery.py
│       │   ├── shadow.py
│       │   └── report.py
│       │
│       ├── services/           # 业务逻辑层
│       │   ├── __init__.py
│       │   ├── chat.py
│       │   ├── audio.py
│       │   ├── transcription.py
│       │   ├── scenario.py
│       │   ├── luna.py
│       │   ├── shadow_evaluator.py
│       │   ├── gallery.py
│       │   └── report_generator.py
│       │
│       └── api/                # API 路由层
│           ├── __init__.py
│           ├── router.py       # 主路由聚合
│           ├── chat.py
│           ├── conversation.py
│           ├── scenario.py
│           ├── luna.py
│           ├── shadow.py
│           ├── gallery.py
│           ├── report.py
│           └── system.py
│
├── static/
│   ├── html/
│   │   ├── index.html
│   │   ├── lobby.html
│   │   ├── gallery.html
│   │   └── debug-audio.html
│   ├── js/
│   │   ├── app.js
│   │   ├── lobby.js
│   │   └── gallery.js
│   └── css/
│       └── style.css
│
├── tests/                      # 测试（扁平结构）
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_chat.py
│   │   ├── test_scenario.py
│   │   └── ...
│   └── integration/
│       └── test_api.py
│
├── data/
├── docs/
├── main.py                     # 根入口（仅调用 src.voice_chat.main）
└── pyproject.toml
```

## 层次职责

### core/ - 核心层
- **依赖**: 无外部依赖（除标准库和 pydantic）
- **职责**: 配置、数据库、异常、常量
- **原则**: 不依赖 services/ 或 api/

### models/ - 模型层
- **依赖**: core/, pydantic
- **职责**: 所有 Pydantic 请求/响应模型
- **原则**: 纯数据结构，无业务逻辑

### services/ - 服务层
- **依赖**: core/, models/, 外部 SDK
- **职责**: 业务逻辑实现
- **原则**: 通过工厂函数获取实例，支持依赖注入

### api/ - 路由层
- **依赖**: core/, models/, services/
- **职责**: HTTP 端点定义、请求验证、响应格式化
- **原则**: 薄层，只做转发，不包含业务逻辑

## 文件迁移映射

### 从 backend/ 到 services/

| 原文件 | 新位置 |
|--------|--------|
| backend/__init__.py | src/voice_chat/services/__init__.py |
| backend/config.py | src/voice_chat/core/config.py |
| backend/database.py | src/voice_chat/core/database.py |
| backend/chat.py | src/voice_chat/services/chat.py |
| backend/audio.py | src/voice_chat/services/audio.py |
| backend/transcription.py | src/voice_chat/services/transcription.py |
| backend/scenario.py | src/voice_chat/services/scenario.py |
| backend/luna.py | src/voice_chat/services/luna.py |
| backend/shadow_evaluator.py | src/voice_chat/services/shadow_evaluator.py |
| backend/gallery.py | src/voice_chat/services/gallery.py |
| backend/report_generator.py | src/voice_chat/services/report_generator.py |

### 从 main.py 模型到 models/

| 模型类 | 新位置 |
|--------|--------|
| ChatRequest, ChatResponse, HistoryItem, ExportData | models/chat.py |
| ConversationCreate/Response/Update/Detail, MessageResponse | models/conversation.py |
| ScenarioGenerateRequest/ChatRequest/SaveRequest | models/scenario.py |
| LunaFeedbackRequest, NotebookEntryRequest | models/luna.py |
| PhraseRequest/UpdateRequest | models/gallery.py |
| ShadowAnalysisRequest/FeedbackRequest/Response, HUD* | models/shadow.py |
| ReportGenerateRequest/Response | models/report.py |

### 从 main.py 路由到 api/

| 路由端点 | 新位置 |
|----------|--------|
| /chat, /history, /clear, /export | api/chat.py |
| /conversations/* | api/conversation.py |
| /api/scenarios/*, /api/scenario-chat | api/scenario.py |
| /api/luna/* | api/luna.py |
| /api/shadow/* | api/shadow.py |
| /api/phrases/* | api/gallery.py |
| /api/reports/* | api/report.py |
| /config, /reload-config, /health, /reset-* | api/system.py |
| /, /lobby, /gallery | api/pages.py |

## 清理项

以下文件/目录应在重构时清理：

1. **临时文件**: `*.log`, `*.png` 截图文件
2. **缓存目录**: `__pycache__/`, `.pytest_cache/`
3. **测试文件**: `static/test-*.html`, `test_wav/`

## 风险评估

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| 导入路径变化 | 所有文件需更新 import | 使用 IDE 重构功能 |
| 测试失败 | 导入路径变化 | 更新 conftest.py |
| 热重载失效 | 路径变化 | 更新 uvicorn 配置 |

## 成功标准

1. 所有测试通过 (`uv run pytest tests/ -v`)
2. 服务正常启动 (`uv run python main.py`)
3. API 端点功能正常
4. 无循环依赖
5. 每个文件 < 300 行
