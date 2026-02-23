# UI 滚动优化实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为所有页面添加垂直滚动支持，确保内容溢出时用户可以滚动查看完整内容。

**Architecture:** 修改 CSS 样式文件，移除阻止滚动的 `overflow: hidden`，为 lobby 和 gallery 页面添加 `overflow-y: auto`，同时保持聊天页面的局部滚动设计不变。

**Tech Stack:** CSS, Playwright (E2E 测试)

---

## Task 1: 编写滚动功能的 E2E 测试

**Files:**
- Create: `tests/e2e/test_scroll_visibility.py`

**Step 1: 编写 lobby 页面滚动测试**

```python
"""
测试页面滚动可见性
"""
import pytest
from playwright.async_api import Page, expect


@pytest.mark.asyncio
async def test_lobby_page_scrollable_when_content_overflows(page: Page, base_url: str):
    """测试 lobby 页面在内容溢出时可滚动"""
    await page.goto(f"{base_url}/static/lobby.html")

    # 设置较小的视口高度模拟内容溢出
    await page.set_viewport_size({"width": 1280, "height": 600})

    # 获取页面滚动高度
    scroll_height = await page.evaluate("document.body.scrollHeight")
    client_height = await page.evaluate("document.body.clientHeight")

    # 如果内容超出视口，验证可以滚动
    if scroll_height > client_height:
        # 滚动到页面底部
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

        # 验证滚动位置已改变
        scroll_y = await page.evaluate("window.scrollY")
        assert scroll_y > 0, "页面应该可以向下滚动"


@pytest.mark.asyncio
async def test_gallery_page_scrollable_when_content_overflows(page: Page, base_url: str):
    """测试 gallery 页面在内容溢出时可滚动"""
    await page.goto(f"{base_url}/static/gallery.html")

    # 设置较小的视口高度模拟内容溢出
    await page.set_viewport_size({"width": 1280, "height": 600})

    # 获取页面滚动高度
    scroll_height = await page.evaluate("document.body.scrollHeight")
    client_height = await page.evaluate("document.body.clientHeight")

    # 如果内容超出视口，验证可以滚动
    if scroll_height > client_height:
        # 滚动到页面底部
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

        # 验证滚动位置已改变
        scroll_y = await page.evaluate("window.scrollY")
        assert scroll_y > 0, "页面应该可以向下滚动"


@pytest.mark.asyncio
async def test_index_page_messages_scrollable(page: Page, base_url: str):
    """测试 index 页面消息列表可滚动"""
    await page.goto(f"{base_url}/static/index.html")

    # 消息列表应该有独立的滚动容器
    messages_list = page.locator(".messages-list")

    # 验证消息列表存在
    await expect(messages_list).to_be_visible()

    # 验证消息列表有 overflow-y: auto 或 scroll
    overflow_y = await messages_list.evaluate(
        "el => window.getComputedStyle(el).overflowY"
    )
    assert overflow_y in ["auto", "scroll"], f"消息列表应该可滚动，当前 overflow-y: {overflow_y}"
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/e2e/test_scroll_visibility.py -v`
Expected: 测试应该失败，因为当前页面不可滚动

**Step 3: 暂时跳过（等待实现代码）**

测试已编写完成，记录当前测试状态。

---

## Task 2: 修改全局 CSS 样式支持滚动

**Files:**
- Modify: `static/style.css`

**Step 1: 修改 html/body 的 overflow 设置**

找到第 73-76 行：
```css
html, body {
    height: 100%;
    overflow: hidden;
}
```

修改为：
```css
html {
    height: 100%;
}

body {
    height: 100%;
    /* 移除 overflow: hidden，允许 lobby/gallery 页面整体滚动 */
    /* index 聊天页面通过 app-layout 控制布局 */
}
```

**Step 2: 为 lobby-page 添加滚动支持**

找到 `.lobby-page` 样式（约第 1665 行）：
```css
.lobby-page {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    min-height: 100vh;
}
```

修改为：
```css
.lobby-page {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    min-height: 100vh;
    overflow-y: auto;
    overflow-x: hidden;
}
```

**Step 3: 为 gallery-page 添加滚动支持**

找到 `.gallery-page` 样式（约第 2369 行）：
```css
.gallery-page {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    min-height: 100vh;
}
```

修改为：
```css
.gallery-page {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    min-height: 100vh;
    overflow-y: auto;
    overflow-x: hidden;
}
```

**Step 4: 添加全局滚动条样式**

在 `:root` 变量定义之后（约第 44 行），添加全局滚动条样式：

```css
/* ============== 全局滚动条样式 ============== */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

::-webkit-scrollbar-track {
    background: transparent;
}

::-webkit-scrollbar-thumb {
    background: rgba(0, 0, 0, 0.2);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: rgba(0, 0, 0, 0.3);
}

/* 暗色主题滚动条 */
[data-theme="dark"] ::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, 0.15);
}

[data-theme="dark"] ::-webkit-scrollbar-thumb:hover {
    background: rgba(255, 255, 255, 0.25);
}

/* lobby/gallery 页面滚动条（暗色背景） */
.lobby-page::-webkit-scrollbar-thumb,
.gallery-page::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, 0.2);
}

.lobby-page::-webkit-scrollbar-thumb:hover,
.gallery-page::-webkit-scrollbar-thumb:hover {
    background: rgba(255, 255, 255, 0.3);
}
```

**Step 5: 确保 app-layout 不影响聊天页面**

验证 `.app-layout` 样式（约第 88 行）保持不变：
```css
.app-layout {
    display: flex;
    height: 100vh;
    overflow: hidden;
}
```

这个样式需要保留，因为聊天页面使用局部滚动设计。

**Step 6: 提交 CSS 修改**

```bash
git add static/style.css
git commit -m "feat(ui): 为 lobby 和 gallery 页面添加滚动支持

- 移除 body 的 overflow: hidden
- 为 lobby-page 和 gallery-page 添加 overflow-y: auto
- 添加全局滚动条样式，支持明暗主题"
```

---

## Task 3: 运行 E2E 测试验证

**Files:**
- Test: `tests/e2e/test_scroll_visibility.py`

**Step 1: 启动服务器**

Run: `uv run python main.py &`
Wait: 等待服务器启动完成

**Step 2: 运行滚动测试**

Run: `uv run pytest tests/e2e/test_scroll_visibility.py -v`

Expected:
```
tests/e2e/test_scroll_visibility.py::test_lobby_page_scrollable_when_content_overflows PASSED
tests/e2e/test_scroll_visibility.py::test_gallery_page_scrollable_when_content_overflows PASSED
tests/e2e/test_scroll_visibility.py::test_index_page_messages_scrollable PASSED
```

**Step 3: 提交测试文件**

```bash
git add tests/e2e/test_scroll_visibility.py
git commit -m "test(e2e): 添加页面滚动可见性测试"
```

---

## Task 4: 使用 Playwright 进行视觉验证

**Files:**
- None (视觉验证)

**Step 1: 启动服务器和 Playwright**

Run: `uv run python main.py`

**Step 2: 使用 Playwright 打开 lobby 页面**

操作：
1. 打开浏览器导航到 `http://localhost:8001/static/lobby.html`
2. 设置视口高度为 600px
3. 点击抽卡按钮生成场景卡片
4. 验证页面可以滚动，底部按钮可见

**Step 3: 验证 gallery 页面**

操作：
1. 导航到 `http://localhost:8001/static/gallery.html`
2. 验证页面可以滚动
3. 验证滚动条样式在暗色背景上清晰可见

**Step 4: 验证 index 页面不受影响**

操作：
1. 导航到 `http://localhost:8001/`
2. 验证聊天布局正常
3. 验证消息列表滚动正常
4. 验证录音按钮固定在底部

---

## Task 5: 最终代码审查与提交

**Step 1: 运行所有测试确保无回归**

Run: `uv run pytest tests/ -v`

**Step 2: 检查 git 状态**

Run: `git status`

**Step 3: 如果有未提交的更改，进行提交**

```bash
git add -A
git commit -m "feat(ui): 完成 UI 滚动优化"
```

---

## 验收标准

1. ✅ lobby 页面在内容溢出时可以垂直滚动
2. ✅ gallery 页面在内容溢出时可以垂直滚动
3. ✅ index 聊天页面的局部滚动设计保持不变
4. ✅ 滚动条在暗色背景上清晰可见
5. ✅ 所有 E2E 测试通过
