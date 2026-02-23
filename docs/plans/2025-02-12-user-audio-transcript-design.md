# 用户音频转文字功能设计

## 需求背景

当前用户发送语音后，前端显示的是 "（语音消息）" 或 "（用户发送了音频）"，不够直观。需要把用户说的音频转换成文字显示。

## 技术方案

### 方案选择

经过调查，Chat Completions API 返回的 `transcript` 字段是 **AI 回复的语音转文字**，不是用户输入的。

要获取用户输入音频的转文字结果，需要单独调用 **Transcription API**：
- 端点：`/v1/audio/transcriptions`
- 模型：`gpt-4o-mini-transcribe`（推荐，更快）或 `whisper-1`（更精确）
- 输入：音频文件（支持多种格式）
- 输出：转写的文字

### 实现架构

```
用户发送音频
    ↓
前端 POST /chat
    ↓
后端处理流程：
    1. 调用 Transcription API → 获取 user_transcript
    2. 调用 Chat Completions API → 获取 AI 回复（audio + text）
    3. 保存消息到数据库（用户消息内容改为 user_transcript）
    ↓
返回给前端：{ user_transcript, audio, text, conversation_id }
    ↓
前端显示用户消息时使用 user_transcript
```

### API 变更

#### 请求（无变化）
```json
POST /chat
{
    "audio": "base64...",
    "format": "webm",
    "system_prompt": "..."
}
```

#### 响应（新增 user_transcript）
```json
{
    "user_transcript": "用户说的话",
    "audio": "AI回复的音频base64",
    "text": "AI回复的文字",
    "conversation_id": "xxx"
}
```

### 数据库变更

无需变更。用户消息的 `content` 字段将存储转写后的文字，而不是 "（用户发送了音频）"。

### 前端变更

`sendChatRequest` 函数需要：
1. 使用 `data.user_transcript` 显示用户消息
2. 如果 `user_transcript` 为空，则 fallback 到 "（语音消息）"

## 实现步骤

### 第一步：后端添加 Transcription 调用（TDD）

1. 编写测试 `tests/test_transcription.py`
   - 测试正常转录
   - 测试转录失败时的 fallback
   - 测试各种音频格式

2. 实现 `backend/transcription.py`
   - `TranscriptionService` 类
   - `transcribe_audio(base64_audio, format) -> str` 方法
   - 使用 `gpt-4o-mini-transcribe` 模型

### 第二步：集成到 ChatManager（TDD）

1. 编写测试 `tests/test_chat.py` 新增测试用例
   - 测试 chat 方法返回 user_transcript
   - 测试转录失败时 chat 仍然正常工作

2. 修改 `backend/chat.py`
   - 在 `chat()` 方法中先调用转录
   - 返回值增加 `user_transcript`

### 第三步：更新 API 端点

1. 修改 `backend/server.py`
   - `/chat` 端点返回 `user_transcript`

### 第四步：前端显示

1. 修改 `static/app.js`
   - `sendChatRequest` 使用 `user_transcript`
   - `addMessageToHistory` 显示转录文字

### 第五步：集成测试

1. 端到端测试验证完整流程

## 错误处理

- 转录失败时，`user_transcript` 返回 `null`
- 前端显示 fallback 文字 "（语音消息）"
- 聊天功能不受影响，继续正常工作

## 配置

在 `config.json` 中新增可选配置：
```json
{
    "transcription_model": "gpt-4o-mini-transcribe",
    "transcription_enabled": true
}
```
