# Voice Chat

基于 GPT-Audio-Mini 的语音对话 Web 应用，帮助你练习英语口语。

## 功能特点

- 按住说话，松开发送的语音交互方式
- 实时语音转文字，AI 语音回复
- 支持自定义系统提示词
- 对话历史记录与导出
- 简洁现代的 Web 界面
- 支持多轮对话上下文
- 场景化对话练习
- 跟读训练模式

## 技术栈

- **后端**: FastAPI + Python
- **前端**: 原生 HTML/CSS/JavaScript
- **录音**: MediaRecorder API (webm 格式)
- **音频转换**: pydub + ffmpeg
- **API**: OpenRouter (兼容 OpenAI SDK)

## 项目结构

```
voice-chat/
├── main.py                      # 应用入口
├── config.json                  # 配置文件
├── src/voice_chat/              # 源码目录
│   ├── main.py                  # FastAPI 应用主模块
│   ├── api/                     # API 路由层
│   │   ├── chat.py              # 聊天接口
│   │   ├── conversation.py      # 对话管理接口
│   │   ├── gallery.py           # 画廊接口
│   │   ├── report.py            # 报告接口
│   │   ├── scenario.py          # 场景接口
│   │   └── ...
│   ├── core/                    # 核心模块
│   │   ├── config.py            # 配置管理
│   │   ├── database.py          # 数据库操作
│   │   ├── constants.py         # 常量定义
│   │   └── exceptions.py        # 异常定义
│   ├── models/                  # Pydantic 模型层
│   │   ├── chat.py              # 聊天模型
│   │   ├── conversation.py      # 对话模型
│   │   └── ...
│   └── services/                # 服务层
│       ├── audio.py             # 音频处理服务
│       ├── chat.py              # 聊天服务
│       └── ...
├── static/                      # 静态资源
│   ├── html/                    # HTML 页面
│   ├── css/                     # 样式文件
│   ├── js/                      # JavaScript
│   └── assets/                  # 其他资源
├── backend/                     # 兼容层（逐步迁移中）
│   └── chat.py                  # 聊天管理器
├── tests/                       # 测试文件
│   └── test_*.py
└── README.md                    # 本文档
```

## 安装步骤

### 1. 安装依赖

使用 uv 管理项目依赖：

```bash
uv sync
```

### 2. 安装 ffmpeg

音频转换需要 ffmpeg：

**Windows:**
```bash
# 使用 choco
choco install ffmpeg

# 或从官网下载: https://ffmpeg.org/download.html
```

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt install ffmpeg  # Ubuntu/Debian
sudo yum install ffmpeg  # CentOS/RHEL
```

### 3. 配置 API Key

编辑 `config.json`，填入你的 OpenRouter API Key：

```json
{
    "openrouter_api_key": "sk-or-v1-你的密钥"
}
```

或者设置环境变量：

```bash
export OPENROUTER_API_KEY="sk-or-v1-你的密钥"
```

### 4. 启动服务

```bash
uv run python main.py
```

服务将在 http://localhost:8001 启动。

## 使用说明

1. **首次使用**：浏览器会请求麦克风权限，请允许
2. **开始对话**：按住"按住说话"按钮开始录音，松开后自动发送
3. **听取回复**：点击消息旁的"播放"按钮听取 AI 语音回复
4. **自定义提示词**：在页面顶部的输入框中修改系统提示词
5. **导出对话**：点击右上角的导出按钮可下载对话记录

## API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 主页 |
| `/chat` | POST | 发送语音聊天请求 |
| `/history` | GET | 获取对话历史 |
| `/clear` | POST | 清空对话历史 |
| `/export` | GET | 导出对话记录 |
| `/config` | GET | 获取配置信息 |
| `/health` | GET | 健康检查 |

### POST /chat

**请求体:**
```json
{
    "audio": "base64_encoded_webm_audio",
    "format": "webm",
    "system_prompt": "可选的自定义提示词"
}
```

**响应:**
```json
{
    "audio": "base64_encoded_wav_audio",
    "text": "AI 回复的文字内容",
    "format": "wav"
}
```

## 配置说明

`config.json` 配置项：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `openrouter_api_key` | OpenRouter API Key | - |
| `model` | 使用的模型 | `openai/gpt-audio-mini` |
| `default_system_prompt` | 默认系统提示词 | 英语对话伙伴 |
| `openrouter_base_url` | API 基础 URL | `https://openrouter.ai/api/v1` |

## 常见问题

### Q: 录音后没有反应？
A: 检查是否已安装 ffmpeg，并确保麦克风权限已授予。

### Q: 提示"API Key 未配置"？
A: 请在 `config.json` 中设置 `openrouter_api_key`，或设置环境变量。

### Q: 音频转换失败？
A: 确认 ffmpeg 已正确安装，可在终端运行 `ffmpeg -version` 验证。

## 开发

### 运行测试

```bash
uv run pytest tests/ -v -s
```

### 启用开发模式（自动重载）

```bash
uv run uvicorn main:app --reload --port 8001
```

## 许可证

MIT
