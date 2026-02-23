# UI 滚动优化设计文档

**日期**: 2026-02-23
**分支**: feat/ui-scroll-optimization
**状态**: 待实施

---

## 问题描述

### 现状
- 多个页面使用了 `overflow: hidden` 或 `min-height: 100vh` 但没有滚动支持
- 当内容超出视口高度时，用户无法滚动查看下方内容

### 影响
- lobby.html: 抽卡结果场景卡片底部信息显示不全
- gallery.html: 词汇卡片网格可能被截断
- 用户体验差，无法查看完整内容

---

## 设计方案

### 滚动行为
- **策略**: 内容溢出时自动显示滚动条
- **理由**: 符合现代 Web 设计习惯，不占用额外空间

### 滚动范围
- **策略**: 页面整体滚动（lobby、gallery 等内容页面）
- **保留现状**: index.html 聊天页面保持现有的局部滚动设计（消息区滚动）

---

## 技术实现

### 1. 修改全局样式 (style.css)

#### 1.1 移除 overflow: hidden
```css
/* 修改前 */
html, body {
    height: 100%;
    overflow: hidden;
}

/* 修改后 */
html, body {
    height: 100%;
    /* overflow: hidden; 移除，允许页面滚动 */
}
```

#### 1.2 为内容页面添加滚动支持
```css
/* lobby 页面滚动支持 */
.lobby-page {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    min-height: 100vh;
    overflow-y: auto; /* 新增 */
}

/* gallery 页面滚动支持 */
.gallery-page {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    min-height: 100vh;
    overflow-y: auto; /* 新增 */
}
```

#### 1.3 优化全局滚动条样式
```css
/* 全局滚动条样式 */
::-webkit-scrollbar {
    width: 8px;
}

::-webkit-scrollbar-track {
    background: transparent;
}

::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, 0.2);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: rgba(255, 255, 255, 0.3);
}

/* 暗色主题滚动条 */
[data-theme="dark"] ::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, 0.15);
}

[data-theme="dark"] ::-webkit-scrollbar-thumb:hover {
    background: rgba(255, 255, 255, 0.25);
}
```

### 2. index.html 保持局部滚动

聊天页面的布局设计是：
- top-bar 固定在顶部
- input-area 固定在底部
- messages-list 中间滚动

这种设计**保持不变**，因为它是聊天应用的标准交互模式。

---

## 需要修改的文件

| 文件 | 修改类型 | 说明 |
|------|---------|------|
| static/style.css | 修改 | 添加全局滚动样式，修改 lobby/gallery 页面样式 |

---

## 测试计划

### 测试场景
1. **lobby 页面**
   - 设置抽卡偏好后点击抽卡
   - 验证场景卡片完整显示
   - 验证底部按钮可见且可操作

2. **gallery 页面**
   - 添加多个词汇卡片
   - 验证页面可滚动查看所有卡片
   - 验证筛选器区域始终可见

3. **index 页面**
   - 验证消息列表滚动正常
   - 验证录音按钮始终固定在底部

### 测试方法
- 使用 Playwright 自动化测试
- 模拟不同视口高度（768px, 900px, 1080px）
- 验证滚动条在内容溢出时出现

---

## 风险评估

- **风险**: 修改 `overflow: hidden` 可能影响现有布局
- **缓解**: 只针对特定页面类名添加滚动支持，不影响 index.html 的聊天布局

---

## 实施步骤

1. 修改 style.css 添加滚动样式
2. 启动服务器进行视觉验证
3. 使用 Playwright 进行自动化测试
4. 根据测试结果迭代优化
