# 浮动导航按钮实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为所有页面添加统一的右下角浮动导航按钮，实现页面间便捷切换

**Architecture:** 纯前端实现，通过 CSS 样式 + JavaScript 交互在各页面添加相同的浮动导航组件，点击展开菜单显示三个页面入口

**Tech Stack:** HTML, CSS, JavaScript (原生), Playwright (E2E 测试)

---

### Task 1: 添加浮动导航 CSS 样式

**Files:**
- Modify: `static/style.css`

**Step 1: 编写 CSS 样式**

在 `static/style.css` 末尾添加浮动导航样式：

```css
/* ========================================
   浮动导航按钮 (Floating Navigation)
   ======================================== */

.floating-nav {
    position: fixed;
    bottom: 24px;
    right: 24px;
    z-index: 1000;
}

.floating-nav-toggle {
    width: 56px;
    height: 56px;
    border-radius: 50%;
    border: none;
    background: var(--accent-color, #6366f1);
    color: white;
    cursor: pointer;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    display: flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.floating-nav-toggle:hover {
    transform: scale(1.05);
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
}

.floating-nav-toggle svg {
    transition: transform 0.3s ease;
}

.floating-nav.open .floating-nav-toggle svg {
    transform: rotate(90deg);
}

.floating-nav-menu {
    position: absolute;
    bottom: 70px;
    right: 0;
    background: var(--bg-secondary, #1e1e2e);
    border-radius: 12px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
    padding: 8px 0;
    min-width: 160px;
    opacity: 0;
    visibility: hidden;
    transform: translateY(10px);
    transition: all 0.2s ease;
}

.floating-nav.open .floating-nav-menu {
    opacity: 1;
    visibility: visible;
    transform: translateY(0);
}

.floating-nav-item {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    color: var(--text-primary, #e0e0e0);
    text-decoration: none;
    transition: background 0.15s ease;
}

.floating-nav-item:hover {
    background: var(--bg-tertiary, #2a2a3e);
}

.floating-nav-item.active {
    color: var(--accent-color, #6366f1);
    background: var(--bg-tertiary, #2a2a3e);
}

.floating-nav-item svg {
    width: 20px;
    height: 20px;
    flex-shrink: 0;
}

.floating-nav-item span {
    font-size: 14px;
    white-space: nowrap;
}

/* 移动端适配 */
@media (max-width: 768px) {
    .floating-nav {
        bottom: 16px;
        right: 16px;
    }

    .floating-nav-toggle {
        width: 48px;
        height: 48px;
    }

    .floating-nav-menu {
        bottom: 60px;
    }
}
```

**Step 2: 验证样式文件语法正确**

无需运行测试，CSS 为静态资源。

**Step 3: Commit**

```bash
git add static/style.css
git commit -m "style: 添加浮动导航按钮 CSS 样式"
```

---

### Task 2: 添加导航组件到主页 (index.html)

**Files:**
- Modify: `static/index.html`

**Step 1: 在 body 结束标签前添加导航组件**

在 `</body>` 前添加：

```html
    <!-- 浮动导航 -->
    <nav class="floating-nav" id="floatingNav">
        <button class="floating-nav-toggle" id="floatingNavToggle" title="导航菜单">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M4 6H20M4 12H20M4 18H20"/>
            </svg>
        </button>
        <div class="floating-nav-menu">
            <a href="/" class="floating-nav-item active">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M12 1C10.3431 1 9 2.34315 9 4V12C9 13.6569 10.3431 15 12 15C13.6569 15 15 13.6569 15 12V4C15 2.34315 13.6569 1 12 1Z"/>
                    <path d="M19 10V12C19 15.866 15.866 19 12 19C8.13401 19 5 15.866 5 12V10H3V12C3 16.5352 6.39291 20.2886 10.75 20.8976V23H13.25V20.8976C17.6071 20.2886 21 16.5352 21 12V10H19Z"/>
                </svg>
                <span>对话</span>
            </a>
            <a href="/lobby" class="floating-nav-item">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect x="3" y="4" width="18" height="18" rx="2"/>
                    <path d="M12 8v8M8 12h8"/>
                </svg>
                <span>口语练习</span>
            </a>
            <a href="/gallery" class="floating-nav-item">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
                    <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>
                </svg>
                <span>图鉴</span>
            </a>
        </div>
    </nav>
```

**Step 2: Commit**

```bash
git add static/index.html
git commit -m "feat: 主页添加浮动导航组件"
```

---

### Task 3: 添加导航交互逻辑到 app.js

**Files:**
- Modify: `static/app.js`

**Step 1: 在文件末尾添加导航交互代码**

```javascript
// ========================================
// 浮动导航交互
// ========================================

function initFloatingNav() {
    const floatingNav = document.getElementById('floatingNav');
    const floatingNavToggle = document.getElementById('floatingNavToggle');

    if (!floatingNav || !floatingNavToggle) return;

    // 点击按钮切换菜单
    floatingNavToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        floatingNav.classList.toggle('open');
    });

    // 点击菜单项后关闭菜单
    floatingNav.querySelectorAll('.floating-nav-item').forEach(item => {
        item.addEventListener('click', () => {
            floatingNav.classList.remove('open');
        });
    });

    // 点击外部关闭菜单
    document.addEventListener('click', (e) => {
        if (!floatingNav.contains(e.target)) {
            floatingNav.classList.remove('open');
        }
    });

    // ESC 键关闭菜单
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            floatingNav.classList.remove('open');
        }
    });
}

// 初始化浮动导航
initFloatingNav();
```

**Step 2: Commit**

```bash
git add static/app.js
git commit -m "feat: app.js 添加浮动导航交互逻辑"
```

---

### Task 4: 添加导航组件到大厅页 (lobby.html)

**Files:**
- Modify: `static/lobby.html`

**Step 1: 在 body 结束标签前添加导航组件**

在 `</body>` 前添加：

```html
    <!-- 浮动导航 -->
    <nav class="floating-nav" id="floatingNav">
        <button class="floating-nav-toggle" id="floatingNavToggle" title="导航菜单">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M4 6H20M4 12H20M4 18H20"/>
            </svg>
        </button>
        <div class="floating-nav-menu">
            <a href="/" class="floating-nav-item">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M12 1C10.3431 1 9 2.34315 9 4V12C9 13.6569 10.3431 15 12 15C13.6569 15 15 13.6569 15 12V4C15 2.34315 13.6569 1 12 1Z"/>
                    <path d="M19 10V12C19 15.866 15.866 19 12 19C8.13401 19 5 15.866 5 12V10H3V12C3 16.5352 6.39291 20.2886 10.75 20.8976V23H13.25V20.8976C17.6071 20.2886 21 16.5352 21 12V10H19Z"/>
                </svg>
                <span>对话</span>
            </a>
            <a href="/lobby" class="floating-nav-item active">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect x="3" y="4" width="18" height="18" rx="2"/>
                    <path d="M12 8v8M8 12h8"/>
                </svg>
                <span>口语练习</span>
            </a>
            <a href="/gallery" class="floating-nav-item">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
                    <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>
                </svg>
                <span>图鉴</span>
            </a>
        </div>
    </nav>
```

**Step 2: Commit**

```bash
git add static/lobby.html
git commit -m "feat: 大厅页添加浮动导航组件"
```

---

### Task 5: 添加导航交互逻辑到 lobby.js

**Files:**
- Modify: `static/lobby.js`

**Step 1: 在文件末尾添加导航交互代码**

```javascript
// ========================================
// 浮动导航交互
// ========================================

function initFloatingNav() {
    const floatingNav = document.getElementById('floatingNav');
    const floatingNavToggle = document.getElementById('floatingNavToggle');

    if (!floatingNav || !floatingNavToggle) return;

    // 点击按钮切换菜单
    floatingNavToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        floatingNav.classList.toggle('open');
    });

    // 点击菜单项后关闭菜单
    floatingNav.querySelectorAll('.floating-nav-item').forEach(item => {
        item.addEventListener('click', () => {
            floatingNav.classList.remove('open');
        });
    });

    // 点击外部关闭菜单
    document.addEventListener('click', (e) => {
        if (!floatingNav.contains(e.target)) {
            floatingNav.classList.remove('open');
        }
    });

    // ESC 键关闭菜单
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            floatingNav.classList.remove('open');
        }
    });
}

// 初始化浮动导航
initFloatingNav();
```

**Step 2: Commit**

```bash
git add static/lobby.js
git commit -m "feat: lobby.js 添加浮动导航交互逻辑"
```

---

### Task 6: 添加导航组件到图鉴页 (gallery.html)

**Files:**
- Modify: `static/gallery.html`

**Step 1: 在 body 结束标签前添加导航组件**

在 `</body>` 前添加：

```html
    <!-- 浮动导航 -->
    <nav class="floating-nav" id="floatingNav">
        <button class="floating-nav-toggle" id="floatingNavToggle" title="导航菜单">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M4 6H20M4 12H20M4 18H20"/>
            </svg>
        </button>
        <div class="floating-nav-menu">
            <a href="/" class="floating-nav-item">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M12 1C10.3431 1 9 2.34315 9 4V12C9 13.6569 10.3431 15 12 15C13.6569 15 15 13.6569 15 12V4C15 2.34315 13.6569 1 12 1Z"/>
                    <path d="M19 10V12C19 15.866 15.866 19 12 19C8.13401 19 5 15.866 5 12V10H3V12C3 16.5352 6.39291 20.2886 10.75 20.8976V23H13.25V20.8976C17.6071 20.2886 21 16.5352 21 12V10H19Z"/>
                </svg>
                <span>对话</span>
            </a>
            <a href="/lobby" class="floating-nav-item">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect x="3" y="4" width="18" height="18" rx="2"/>
                    <path d="M12 8v8M8 12h8"/>
                </svg>
                <span>口语练习</span>
            </a>
            <a href="/gallery" class="floating-nav-item active">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
                    <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>
                </svg>
                <span>图鉴</span>
            </a>
        </div>
    </nav>
```

**Step 2: Commit**

```bash
git add static/gallery.html
git commit -m "feat: 图鉴页添加浮动导航组件"
```

---

### Task 7: 添加导航交互逻辑到 gallery.js

**Files:**
- Modify: `static/gallery.js`

**Step 1: 在文件末尾添加导航交互代码**

```javascript
// ========================================
// 浮动导航交互
// ========================================

function initFloatingNav() {
    const floatingNav = document.getElementById('floatingNav');
    const floatingNavToggle = document.getElementById('floatingNavToggle');

    if (!floatingNav || !floatingNavToggle) return;

    // 点击按钮切换菜单
    floatingNavToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        floatingNav.classList.toggle('open');
    });

    // 点击菜单项后关闭菜单
    floatingNav.querySelectorAll('.floating-nav-item').forEach(item => {
        item.addEventListener('click', () => {
            floatingNav.classList.remove('open');
        });
    });

    // 点击外部关闭菜单
    document.addEventListener('click', (e) => {
        if (!floatingNav.contains(e.target)) {
            floatingNav.classList.remove('open');
        }
    });

    // ESC 键关闭菜单
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            floatingNav.classList.remove('open');
        }
    });
}

// 初始化浮动导航
initFloatingNav();
```

**Step 2: Commit**

```bash
git add static/gallery.js
git commit -m "feat: gallery.js 添加浮动导航交互逻辑"
```

---

### Task 8: 编写 E2E 测试并用 Playwright 审查

**Files:**
- Create: `tests/test_floating_navigation.py`

**Step 1: 编写 E2E 测试**

```python
"""
浮动导航按钮 E2E 测试
"""
import pytest
from playwright.sync_api import Page, expect


BASE_URL = "http://localhost:8001"


class TestFloatingNavigation:
    """浮动导航按钮测试套件"""

    def test_floating_nav_exists_on_home_page(self, page: Page):
        """主页应显示浮动导航按钮"""
        page.goto(BASE_URL + "/")
        nav = page.locator("#floatingNav")
        expect(nav).to_be_visible()

    def test_floating_nav_exists_on_lobby_page(self, page: Page):
        """大厅页应显示浮动导航按钮"""
        page.goto(BASE_URL + "/lobby")
        nav = page.locator("#floatingNav")
        expect(nav).to_be_visible()

    def test_floating_nav_exists_on_gallery_page(self, page: Page):
        """图鉴页应显示浮动导航按钮"""
        page.goto(BASE_URL + "/gallery")
        nav = page.locator("#floatingNav")
        expect(nav).to_be_visible()

    def test_click_toggle_opens_menu(self, page: Page):
        """点击按钮应展开菜单"""
        page.goto(BASE_URL + "/")
        nav = page.locator("#floatingNav")
        toggle = page.locator("#floatingNavToggle")
        menu = page.locator(".floating-nav-menu")

        # 初始状态菜单隐藏
        expect(nav).not_to_have_class("open")

        # 点击按钮
        toggle.click()

        # 菜单展开
        expect(nav).to_have_class("open")
        expect(menu).to_be_visible()

    def test_click_outside_closes_menu(self, page: Page):
        """点击外部区域应关闭菜单"""
        page.goto(BASE_URL + "/")
        nav = page.locator("#floatingNav")
        toggle = page.locator("#floatingNavToggle")

        # 打开菜单
        toggle.click()
        expect(nav).to_have_class("open")

        # 点击页面其他区域
        page.locator("body").click(position={"x": 100, "y": 100})

        # 菜单关闭
        expect(nav).not_to_have_class("open")

    def test_escape_key_closes_menu(self, page: Page):
        """按 ESC 键应关闭菜单"""
        page.goto(BASE_URL + "/")
        nav = page.locator("#floatingNav")
        toggle = page.locator("#floatingNavToggle")

        # 打开菜单
        toggle.click()
        expect(nav).to_have_class("open")

        # 按 ESC
        page.keyboard.press("Escape")

        # 菜单关闭
        expect(nav).not_to_have_class("open")

    def test_navigate_to_lobby_from_home(self, page: Page):
        """从主页导航到大厅页"""
        page.goto(BASE_URL + "/")
        toggle = page.locator("#floatingNavToggle")
        toggle.click()

        # 点击口语练习链接
        page.locator(".floating-nav-item[href='/lobby']").click()

        # 验证跳转
        expect(page).to_have_url(BASE_URL + "/lobby")

    def test_navigate_to_gallery_from_home(self, page: Page):
        """从主页导航到图鉴页"""
        page.goto(BASE_URL + "/")
        toggle = page.locator("#floatingNavToggle")
        toggle.click()

        # 点击图鉴链接
        page.locator(".floating-nav-item[href='/gallery']").click()

        # 验证跳转
        expect(page).to_have_url(BASE_URL + "/gallery")

    def test_active_state_on_current_page(self, page: Page):
        """当前页面的导航项应有 active 状态"""
        # 主页
        page.goto(BASE_URL + "/")
        home_item = page.locator(".floating-nav-item[href='/']")
        expect(home_item).to_have_class("active")

        # 大厅页
        page.goto(BASE_URL + "/lobby")
        lobby_item = page.locator(".floating-nav-item[href='/lobby']")
        expect(lobby_item).to_have_class("active")

        # 图鉴页
        page.goto(BASE_URL + "/gallery")
        gallery_item = page.locator(".floating-nav-item[href='/gallery']")
        expect(gallery_item).to_have_class("active")
```

**Step 2: 运行 E2E 测试验证功能**

```bash
uv run pytest tests/test_floating_navigation.py -v --headed
```

**Step 3: 根据测试结果修复问题（如有）**

循环执行：运行测试 → 检查失败 → 修复代码 → 重新测试

**Step 4: Commit**

```bash
git add tests/test_floating_navigation.py
git commit -m "test: 添加浮动导航 E2E 测试"
```

---

### Task 9: 清理旧导航代码（可选优化）

**Files:**
- Modify: `static/lobby.html`
- Modify: `static/gallery.html`

**Step 1: 移除重复的导航链接**

检查并移除页面头部冗余的导航链接，保持统一的浮动导航体验。

**Step 2: Commit**

```bash
git add static/lobby.html static/gallery.html
git commit -m "refactor: 清理旧导航代码，统一使用浮动导航"
```

---

### Task 10: 最终审查与合并

**Step 1: 确保所有测试通过**

```bash
uv run pytest tests/ -v
```

**Step 2: 手动 Playwright 审查**

启动服务器，用 Playwright 逐页验证导航功能正常。

**Step 3: 合并到 main**

```bash
git checkout main
git merge feat/floating-navigation
```
