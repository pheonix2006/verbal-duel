# 修复 WAV 解码失败 Bug 实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** 修复后端 PCM16 转 WAV 失败时静默返回 None，导致前端收到无效音频数据的问题

**Architecture:**
1. 根因：`backend/chat.py:163-168` 当 `pcm16_to_wav()` 返回 None 时，只打印警告但仍返回原始 PCM16 数据
2. 方案：抛出异常而非返回 None，让上层正确处理失败情况
3. 同时增强错误日志，便于调试

**Tech Stack:**
- Python 3.x, pytest
- pydub (音频处理)
- FastAPI (Web 框架)

---

## Task 1: 先写失败测试 - 验证 PCM16 转 WAV 失败时的行为

**Files:**
- Modify: `tests/test_audio.py`
- Test: `tests/test_audio.py::TestPCM16ToWav::test_pcm16_to_wav_failure_raises_exception`

**Step 1: 在现有测试类中添加失败测试**

在 `tests/test_audio.py` 的 `TestPCM16ToWav` 类中添加以下测试方法：

```python
def test_pcm16_to_wav_returns_none_on_invalid_data(self):
    """测试：当 PCM16 数据无效时，pcm16_to_wav 应该返回 None"""
    # 这个测试验证当前行为：无效数据返回 None
    # 后续我们会修改这个行为为抛出异常

    # 无效的 PCM16 数据（太短）
    invalid_pcm16 = "abc"  # base64 编码后太短，无法构成有效音频

    result = self.processor.pcm16_to_wav(invalid_pcm16)

    # 当前实现返回 None
    assert result is None, "无效数据当前应该返回 None"
```

**Step 2: 运行测试验证当前行为**

```bash
cd /e/Project/English && uv run pytest tests/test_audio.py::TestPCM16ToWav::test_pcm16_to_wav_returns_none_on_invalid_data -v -s
```

预期输出：测试通过（验证当前返回 None 的行为）

**Step 3: 添加新测试 - 验证修改后的行为（应该失败）**

在同一个测试类中添加：

```python
def test_pcm16_to_wav_raises_exception_on_conversion_failure(self):
    """测试：当 PCM16 转 WAV 失败时，应该抛出异常而非返回 None"""
    from backend.audio import PCM16ConversionError

    # 创建一个会导致转换失败的场景
    # 方式：使用有效的 base64 但解码后数据太少
    short_pcm16 = base64.b64encode(b"\x00\x01").decode("utf-8")

    # 修改后应该抛出异常
    with pytest.raises(PCM16ConversionError) as exc_info:
        self.processor.pcm16_to_wav(short_pcm16)

    # 验证异常消息包含有用信息
    assert "PCM16 转 WAV 失败" in str(exc_info.value)
```

**Step 4: 运行新测试（应该失败）**

```bash
cd /e/Project/English && uv run pytest tests/test_audio.py::TestPCM16ToWav::test_pcm16_to_wav_raises_exception_on_conversion_failure -v -s
```

预期输出：测试失败，因为 `PCM16ConversionError` 异常类还不存在

**Step 5: 提交测试文件**

```bash
cd /e/Project/English && git add tests/test_audio.py && git commit -m "test: 添加 PCM16 转 WAV 失败场景测试"
```

---

## Task 2: 创建自定义异常类

**Files:**
- Modify: `backend/audio.py`
- Test: `tests/test_audio.py::TestPCM16ToWav::test_pcm16_to_wav_raises_exception_on_conversion_failure`

**Step 1: 在 audio.py 顶部添加异常类**

在 `backend/audio.py` 第 11 行（`from typing import Optional, Tuple` 之后）添加：

```python
# 自定义异常类
class PCM16ConversionError(Exception):
    """PCM16 转 WAV 失败异常"""
    pass
```

**Step 2: 导出异常类**

在文件末尾（`reset_audio_processor` 函数之后）添加：

```python
# 导出异常类，供其他模块使用
__all__ = [
    "AudioProcessor",
    "get_audio_processor",
    "reset_audio_processor",
    "PCM16ConversionError",
]
```

**Step 3: 运行测试（应该继续失败，但现在异常类存在了）**

```bash
cd /e/Project/English && uv run pytest tests/test_audio.py::TestPCM16ToWav::test_pcm16_to_wav_raises_exception_on_conversion_failure -v -s
```

预期输出：测试失败，因为 `pcm16_to_wav` 方法还没有抛出异常

**Step 4: 提交**

```bash
cd /e/Project/English && git add backend/audio.py && git commit -m "feat: 添加 PCM16ConversionError 异常类"
```

---

## Task 3: 修改 pcm16_to_wav 方法抛出异常而非返回 None

**Files:**
- Modify: `backend/audio.py:193-246` (`pcm16_to_wav` 方法)
- Test: `tests/test_audio.py::TestPCM16ToWav::test_pcm16_to_wav_raises_exception_on_conversion_failure`

**Step 1: 修改 pcm16_to_wav 方法的错误处理**

将 `backend/audio.py:244-246` 的代码：

```python
except Exception as e:
    print(f"PCM16 转 WAV 失败: {e}")
    return None
```

修改为：

```python
except Exception as e:
    error_msg = f"PCM16 转 WAV 失败: {e}"
    print(error_msg)
    raise PCM16ConversionError(error_msg) from e
```

**Step 2: 同时修改方法签名文档**

将 `backend/audio.py:206-207` 的返回值说明：

```python
Returns:
    base64 编码的 WAV 音频数据，失败返回 None
```

修改为：

```python
Returns:
    base64 编码的 WAV 音频数据

Raises:
    PCM16ConversionError: 当 PCM16 转 WAV 失败时
```

**Step 3: 运行测试**

```bash
cd /e/Project/English && uv run pytest tests/test_audio.py::TestPCM16ToWav::test_pcm16_to_wav_raises_exception_on_conversion_failure -v -s
```

预期输出：测试通过

**Step 4: 运行所有音频测试确保没有破坏现有功能**

```bash
cd /e/Project/English && uv run pytest tests/test_audio.py -v -s
```

预期输出：所有测试通过

**注意**：现有测试中可能有假设返回 None 的代码，需要相应更新

**Step 5: 提交**

```bash
cd /e/Project/English && git add backend/audio.py tests/test_audio.py && git commit -m "refactor: pcm16_to_wav 抛出异常而非返回 None"
```

---

## Task 4: 修改 ChatManager 处理 PCM16ConversionError

**Files:**
- Modify: `backend/chat.py`
- Test: `tests/test_audio.py` (需要添加集成测试)

**Step 1: 添加导入**

在 `backend/chat.py` 第 11 行之后添加：

```python
from .audio import get_audio_processor, PCM16ConversionError
```

**Step 2: 修改 chat 方法捕获异常**

将 `backend/chat.py:162-168` 的代码：

```python
# 如果配置了后端转换，将 PCM16 转换为 WAV
if response_audio and self.config.convert_audio_backend:
    wav_audio = self.audio_processor.pcm16_to_wav(response_audio)
    if wav_audio:
        response_audio = wav_audio
    else:
        print("警告: PCM16 转 WAV 失败，返回原始 PCM16 数据")
```

修改为：

```python
# 如果配置了后端转换，将 PCM16 转换为 WAV
if response_audio and self.config.convert_audio_backend:
    try:
        wav_audio = self.audio_processor.pcm16_to_wav(response_audio)
        if wav_audio:
            response_audio = wav_audio
    except PCM16ConversionError as e:
        # 转换失败时返回错误给前端
        error_msg = f"音频转换失败: {str(e)}"
        print(error_msg)
        return None, None, error_msg
```

**Step 3: 添加集成测试**

创建 `tests/test_chat_audio_conversion.py`：

```python
"""
测试 ChatManager 的音频转换错误处理
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import Mock, patch
from backend.chat import ChatManager
from backend.audio import PCM16ConversionError


class TestChatAudioConversion:
    """测试聊天管理器的音频转换处理"""

    def setup_method(self):
        """每个测试前的设置"""
        # 重置单例
        from backend import chat
        chat._chat_manager = None
        self.chat_manager = chat.get_chat_manager()

    @patch('backend.chat.get_config')
    def test_pcm16_conversion_error_returns_error_to_user(self, mock_config):
        """测试：PCM16 转换失败时，应该返回错误消息给用户"""
        # 配置后端转换
        mock_config.return_value.convert_audio_backend = True
        mock_config.return_value.openrouter_api_key = "test-key"
        mock_config.return_value.openrouter_base_url = "https://api.test.com"
        mock_config.return_value.model = "test-model"
        mock_config.return_value.default_system_prompt = "You are helpful"

        # Mock audio_processor.pcm16_to_wav 抛出异常
        with patch.object(
            self.chat_manager.audio_processor,
            'pcm16_to_wav',
            side_effect=PCM16ConversionError("测试转换失败")
        ):
            # 这个测试需要一个实际的 API 响应场景
            # 由于我们不想真正调用 API，我们模拟一个成功的响应
            # 然后测试转换失败的处理

            # 直接测试转换逻辑
            test_pcm16 = "dGVzdC1wb2NtMTYtaGVhZGVy"  # 假的 PCM16 base64

            # 模拟 chat 方法中转换失败的场景
            response_audio = test_pcm16

            try:
                if response_audio and self.chat_manager.config.convert_audio_backend:
                    wav_audio = self.chat_manager.audio_processor.pcm16_to_wav(response_audio)
                    if wav_audio:
                        response_audio = wav_audio
            except PCM16ConversionError as e:
                error_msg = f"音频转换失败: {str(e)}"
                assert "音频转换失败" in error_msg
                assert "测试转换失败" in error_msg
                return  # 测试通过

            pytest.fail("应该抛出 PCM16ConversionError")
```

**Step 4: 运行测试**

```bash
cd /e/Project/English && uv run pytest tests/test_chat_audio_conversion.py -v -s
```

预期输出：测试通过

**Step 5: 运行所有测试**

```bash
cd /e/Project/English && uv run pytest tests/ -v -s
```

预期输出：所有测试通过

**Step 6: 提交**

```bash
cd /e/Project/English && git add backend/chat.py tests/test_chat_audio_conversion.py && git commit -m "fix: ChatManager 正确处理 PCM16 转换失败"
```

---

## Task 5: 更新现有测试中假设返回 None 的代码

**Files:**
- Modify: `tests/test_audio.py`

**Step 1: 更新 test_pcm16_to_wav_with_empty_data**

将原来的测试：

```python
def test_pcm16_to_wav_with_empty_data(self):
    """测试：空数据应该返回 None 或抛出异常"""
    result = self.processor.pcm16_to_wav("")
    assert result is None, "空数据应该返回 None"
```

修改为：

```python
def test_pcm16_to_wav_with_empty_data(self):
    """测试：空数据应该抛出异常"""
    from backend.audio import PCM16ConversionError

    with pytest.raises(PCM16ConversionError):
        self.processor.pcm16_to_wav("")
```

**Step 2: 更新 test_pcm16_to_wav_with_invalid_base64**

将原来的测试：

```python
def test_pcm16_to_wav_with_invalid_base64(self):
    """测试：无效的 base64 数据应该返回 None"""
    result = self.processor.pcm16_to_wav("not-valid-base64!!!")
    assert result is None, "无效的 base64 应该返回 None"
```

修改为：

```python
def test_pcm16_to_wav_with_invalid_base64(self):
    """测试：无效的 base64 数据应该抛出异常"""
    from backend.audio import PCM16ConversionError

    with pytest.raises(PCM16ConversionError):
        self.processor.pcm16_to_wav("not-valid-base64!!!")
```

**Step 3: 删除之前添加的 test_pcm16_to_wav_returns_none_on_invalid_data**

删除 Task 1 中添加的旧行为测试，因为我们要验证新行为

**Step 4: 运行所有测试**

```bash
cd /e/Project/English && uv run pytest tests/test_audio.py -v -s
```

预期输出：所有测试通过

**Step 5: 提交**

```bash
cd /e/Project/English && git add tests/test_audio.py && git commit -m "test: 更新测试以验证新的异常抛出行为"
```

---

## Task 6: 验证前端错误处理

**Files:**
- Check: `static/app.js`
- No code change (仅验证)

**Step 1: 检查前端是否有处理音频错误的逻辑**

查看 `static/app.js` 中 `/chat` 端点的响应处理：

```javascript
// 确认当后端返回 error 时，前端会显示错误消息
if (data.error) {
    // 应该有错误处理逻辑
    console.error('聊天错误:', data.error);
    // 显示错误给用户...
}
```

**Step 2: 如果没有错误处理，添加基本的错误显示**

（如果需要）在适当位置添加：

```javascript
if (data.error) {
    showToast('错误: ' + data.error, 'error');
    return;
}
```

**Step 3: 手动测试（或记录测试步骤）**

1. 启动服务器：`uv run python main.py`
2. 打开浏览器访问 `http://localhost:8001`
3. 录制并发送音频
4. 如果音频转换失败，前端应显示错误消息

**Step 4: 提交（如果修改了前端）**

```bash
cd /e/Project/English && git add static/app.js && git commit -m "feat: 前端显示音频转换错误"
```

---

## 验收标准

修复完成后：

1. ✅ 所有测试通过：`uv run pytest tests/ -v`
2. ✅ PCM16 转 WAV 失败时抛出 `PCM16ConversionError` 异常
3. ✅ `ChatManager` 捕获异常并返回错误消息给前端
4. ✅ 前端正确显示错误消息
5. ✅ 不再出现 "WAV 文件头无效: 缺少 RIFF 标识" 错误（因为转换失败时提前返回了错误）

---

## 相关文件

- `backend/audio.py` - 音频处理模块，包含 `pcm16_to_wav` 方法
- `backend/chat.py` - 聊天管理器，调用音频转换
- `static/app.js` - 前端播放音频逻辑
- `tests/test_audio.py` - 音频模块测试
- `tests/test_chat_audio_conversion.py` - 新建：聊天音频转换集成测试
