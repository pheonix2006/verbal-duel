# 历史对话音频播放修复

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 修复历史会话中的音频无法播放的问题

**Architecture:** 前端在加载历史会话时未正确传递 audio_path 到 addMessageToHistory，需要修复参数传递

**Tech Stack:** JavaScript (frontend), FastAPI (backend)

---

## 问题分析

**文件:** `static/app.js`
**位置:** 第 1419-1426 行，`loadConversationDetail` 函数

**Bug:**
```javascript
// 当前代码
data.messages.forEach(msg => {
    let audioData = null;
    if (msg.audio_path) {
        audioData = msg.audio_path;  // 获取了路径
    }
    addMessageToHistory(msg.role, msg.content || '', null);  // ❌ 传 null 而非 audioData
});
```

**正确做法:** 需要根据 `audio_path` 获取音频文件的 base64 数据

---

### Task 1: 创建音频文件获取 API

**目的:** 后端提供根据音频路径获取文件内容的接口

**Files:**
- Modify: `main.py` (添加新的 API 端点)

**Step 1: 添加获取音频文件的 API 端点**

在 `main.py` 中添加：

```python
@app.get("/audio/{conversation_id}/{filename}")
async def get_audio_file(conversation_id: str, filename: str):
    """
    获取指定会话的音频文件

    返回音频文件的 base64 编码内容
    """
    import os
    import base64
    from backend.database import get_audio_dir

    # 安全检查：确保 conversation_id 是有效的 UUID 格式
    import re
    if not re.match(r'^[a-f0-9-]{36}$', conversation_id):
        raise HTTPException(status_code=400, detail="无效的会话 ID")

    # 安全检查：确保文件名合法
    if not re.match(r'^[\w_\-\.]+\.wav$', filename):
        raise HTTPException(status_code=400, detail="无效的文件名")

    audio_dir = get_audio_dir()
    file_path = os.path.join(audio_dir, conversation_id, filename)

    # 检查文件是否存在
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="音频文件不存在")

    # 读取文件并转换为 base64
    with open(file_path, 'rb') as f:
        audio_data = f.read()

    base64_data = base64.b64encode(audio_data).decode('utf-8')

    return {"audio": base64_data}
```

**位置:** 添加在 `@app.delete("/conversations/{conversation_id}")` 之后（约第 440 行附近）

**Step 2: 重启服务验证**

运行: `uv run python main.py`
Expected: 服务正常启动，新端点注册成功

---

### Task 2: 修改前端加载历史音频逻辑

**目的:** 前端通过新 API 获取音频 base64 数据并正确传递

**Files:**
- Modify: `static/app.js` (修改 `loadConversationDetail` 函数)

**Step 1: 修改 loadConversationDetail 函数**

将第 1418-1428 行的代码替换为：

```javascript
if (data.messages && data.messages.length > 0) {
    // 使用 Promise 并行加载所有音频
    const messagePromises = data.messages.map(async msg => {
        let audioData = null;
        if (msg.audio_path) {
            try {
                // audio_path 格式: "data/audio/{conversation_id}/{filename}"
                // 提取 conversation_id 和 filename
                const pathParts = msg.audio_path.split('/');
                const filename = pathParts[pathParts.length - 1];
                const conversationId = pathParts[pathParts.length - 2];

                // 调用 API 获取音频 base64
                const audioResponse = await fetch(`/audio/${conversationId}/${filename}`);
                if (audioResponse.ok) {
                    const audioJson = await audioResponse.json();
                    audioData = audioJson.audio;
                    console.log('[历史音频] 加载成功:', filename, '长度:', audioData?.length);
                } else {
                    console.warn('[历史音频] 加载失败:', msg.audio_path);
                }
            } catch (e) {
                console.error('[历史音频] 加载异常:', e);
            }
        }
        return { msg, audioData };
    });

    // 等待所有音频加载完成
    const messagesWithAudio = await Promise.all(messagePromises);

    // 添加到历史记录
    messagesWithAudio.forEach(({ msg, audioData }) => {
        addMessageToHistory(msg.role, msg.content || '', audioData);
    });

    scrollToBottom();
}
```

**Step 2: 测试修复效果**

1. 重启服务
2. 打开浏览器，访问 http://localhost:8001/
3. 进行一段语音对话
4. 切换到其他会话再切回来（或刷新页面）
5. 点击历史消息的播放按钮

Expected: 历史消息中的音频可以正常播放

---

### Task 3: 编写测试

**目的:** 确保修复有效且防止回归

**Files:**
- Create: `tests/test_audio_api.py`

**Step 1: 编写音频 API 测试**

```python
"""
测试音频文件 API
"""
import os
import base64
import pytest
from fastapi.testclient import TestClient

from main import app
from backend.database import init_db, create_conversation, create_message, get_audio_dir

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    """每个测试前初始化数据库"""
    init_db()
    yield
    # 清理测试数据
    import shutil
    audio_dir = get_audio_dir()
    if os.path.exists(audio_dir):
        shutil.rmtree(audio_dir)
    os.makedirs(audio_dir, exist_ok=True)


def test_get_audio_file_success():
    """测试成功获取音频文件"""
    # 创建测试会话和消息
    conversation = create_conversation()
    conv_id = conversation.id

    # 创建测试音频文件
    import uuid
    filename = f"{int(uuid.uuid4().hex[:16], 16)}_assistant.wav"
    conv_audio_dir = os.path.join(get_audio_dir(), conv_id)
    os.makedirs(conv_audio_dir, exist_ok=True)

    # 创建最小的 WAV 文件
    wav_data = base64.b64decode("UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=")
    with open(os.path.join(conv_audio_dir, filename), 'wb') as f:
        f.write(wav_data)

    # 调用 API
    response = client.get(f"/audio/{conv_id}/{filename}")

    assert response.status_code == 200
    data = response.json()
    assert "audio" in data
    assert len(data["audio"]) > 0


def test_get_audio_file_not_found():
    """测试音频文件不存在"""
    import uuid
    conv_id = str(uuid.uuid4())
    filename = "nonexistent.wav"

    response = client.get(f"/audio/{conv_id}/{filename}")

    assert response.status_code == 404


def test_get_audio_file_invalid_conversation_id():
    """测试无效的会话 ID"""
    response = client.get("/audio/../../../etc/passwd/test.wav")

    assert response.status_code == 400


def test_get_audio_file_invalid_filename():
    """测试无效的文件名"""
    import uuid
    conv_id = str(uuid.uuid4())

    response = client.get(f"/audio/{conv_id}/../../test.wav")

    assert response.status_code == 400
```

**Step 2: 运行测试**

```bash
uv run pytest tests/test_audio_api.py -v
```

Expected: 所有测试通过

---

### Task 4: 提交修复

**Step 1: 提交代码**

```bash
git add main.py static/app.js tests/test_audio_api.py
git commit -m "fix: 修复历史会话音频无法播放的问题

- 添加 /audio/{conversation_id}/{filename} API 端点
- 前端 loadConversationDetail 现在正确加载并传递音频数据
- 添加安全验证防止路径遍历攻击
- 添加音频 API 测试"
```
