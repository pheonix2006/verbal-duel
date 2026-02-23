# TDD 测试补充计划

**日期**: 2025-02-09
**目标**: 为现有代码补充完整的 TDD 测试，包括真实 API 联通测试

## 当前状态

### 已有测试
- `tests/test_audio.py` - audio.py 的测试（13 个测试全部通过）

### 需要补充的模块
| 模块 | 功能 | 测试优先级 |
|------|------|-----------|
| `backend/config.py` | 配置管理 | 中 |
| `backend/chat.py` | OpenRouter API 集成 | 高 |
| `main.py` | FastAPI 路由 | 中 |

---

## 测试设计

### 1. `test_config.py` - 配置管理测试

**测试用例**：
- ✓ 默认配置加载（验证各字段默认值）
- ✓ 从 config.json 加载配置
- ✓ 从环境变量加载 API Key（优先级高于文件）
- ✓ 配置重置功能（reset_config）
- ✓ 配置字段验证（model, base_url 等）

### 2. `test_chat.py` - 聊天管理测试

#### 2.1 单元测试（不使用真实 API）
- ✓ ChatManager 初始化
- ✓ 历史记录添加/获取/清空
- ✓ 系统提示词设置和更新
- ✓ 音频格式验证（无效 base64 处理）

#### 2.2 集成测试（使用真实 API）
- ✓ 真实 gpt-audio-mini 模型调用
  - 输入：短静音 WAV 音频
  - 验证：返回有效音频和文字
- ✓ 多轮对话上下文保持
  - 第一轮：发送问候
  - 第二轮：引用之前内容
  - 验证：模型能记住上下文
- ✓ 错误处理
  - 无效 API Key
  - 网络超时
  - 无效音频格式

### 3. `test_main.py` - FastAPI 端点测试

使用 `httpx.AsyncClient` 或 `TestClient` 测试：

- ✓ GET `/` - 返回主页 HTML
- ✓ GET `/health` - 健康检查
- ✓ GET `/config` - 配置信息（不暴露 API Key）
- ✓ GET `/history` - 获取历史记录
- ✓ POST `/clear` - 清空历史
- ✓ GET `/export` - 导出历史
- ✓ POST `/chat` - 完整聊天流程（使用 mock 音频数据）

---

## 实施步骤

### Step 1: 创建测试文件骨架
```
tests/
├── __init__.py
├── test_audio.py      # 已存在
├── test_config.py     # 新建
├── test_chat.py       # 新建
└── test_main.py       # 新建
```

### Step 2: 按优先级实现测试
1. **高优先级**: `test_chat.py`（核心功能）
2. **中优先级**: `test_main.py`（API 端点）
3. **中优先级**: `test_config.py`（配置管理）

### Step 3: 真实 API 测试配置
- 使用环境变量 `OPENROUTER_API_KEY` 或读取 config.json
- 标记集成测试为 `@pytest.mark.integration`
- 默认跳过集成测试，用 `pytest -m integration` 单独运行

### Step 4: 验证所有测试通过
```bash
# 运行所有测试（跳过集成测试）
uv run pytest tests/ -v

# 运行集成测试
uv run pytest tests/ -m integration -v

# 运行所有测试（包括集成测试）
uv run pytest tests/ -v -m ""
```

---

## 测试依赖

需要添加到 `pyproject.toml`：
```toml
[project.optional-dependencies]
test = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
    "httpx>=0.24",  # 用于 TestClient
]
```

---

## 成功标准

- [ ] 所有单元测试通过（不依赖外部 API）
- [ ] 真实 API 集成测试通过（需要有效 API Key）
- [ ] 测试覆盖率 > 80%
- [ ] 所有测试可独立运行
- [ ] CI/CD 友好（集成测试可跳过）

---

## 注意事项

1. **API Key 安全**: 真实 API Key 从 config.json 读取，不硬编码
2. **测试隔离**: 每个测试后清理状态，避免互相影响
3. **Mock 策略**: 单元测试使用 mock，集成测试使用真实 API
4. **性能考虑**: 集成测试数量控制，避免消耗过多 API 配额
