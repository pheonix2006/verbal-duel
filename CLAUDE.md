# Voice Chat - 开发约束

## 项目概述

基于 `openai/gpt-audio-mini` 的语音对话 Web 应用 Demo 阶段。

## 技术栈

- **Python 包管理**: `uv` (所有依赖通过 `uv` 安装)
- **后端框架**: FastAPI
- **前端**: 原生 HTML/JS/CSS
- **音频处理**: pydub + ffmpeg
- **API**: OpenRouter (OpenAI 兼容)

## 开发约束

### TDD 强制要求

**所有功能开发和 Bug 修复必须遵循 TDD 流程：**

1. 先写测试用例 → 运行测试（失败）→ 实现代码 → 运行测试（通过）
2. 测试框架: `pytest`
3. 测试文件位置: `tests/test_*.py`
4. 运行测试: `uv run pytest tests/ -v -s`

### 代码规范

- **Python**: 遵循 PEP 8
- **注释语言**: 中文
- **函数文档**: 使用 docstring 说明功能和参数


### 常用命令

```bash
# 启动服务器（自动清理 8001 端口）
uv run python main.py

# 运行测试
uv run pytest tests/ -v -s

# 安装依赖
uv pip install <package>
```

### 注意事项

- ffmpeg 路径已配置: `C:\Users\MR\AppData\Local\Microsoft\WinGet\Packages\...`
- 服务器启动时会自动清理占用 8001 端口的进程
- API Key 存储在 `config.json` 中，请勿提交到版本控制

---

## AI 辅助开发规范

### Superpowers 子代理开发

**强制遵循 Superpowers 工作流：**

1. **技能调用优先级** - 任何任务开始前必须先检查并调用相关技能
2. **适用场景**：
   - `brainstorming` - 创建新功能、组件或修改行为前必须使用
   - `test-driven-development` - 所有功能开发和 Bug 修复必须使用
   - `systematic-debugging` - 遇到 Bug、测试失败或异常行为时必须使用
   - `writing-plans` - 有多步骤任务需求时，在接触代码前使用
   - `verification-before-completion` - 声明工作完成前必须使用

3. **子代理驱动开发** - 复杂任务使用 `subagent-driven-development` 执行独立任务

### Serena LSP 工具使用

**优先使用语义化代码操作工具：**

1. **代码探索优先级**：
   - `get_symbols_overview` - 理解新文件的首选工具
   - `find_symbol` - 按名称路径搜索符号
   - `find_referencing_symbols` - 查找符号引用关系
   - `search_for_pattern` - 非符号代码或配置文件搜索

2. **代码编辑优先级**：
   - `replace_symbol_body` - 替换整个符号定义
   - `insert_after_symbol` / `insert_before_symbol` - 在符号位置插入代码
   - `rename_symbol` - 重命名符号（自动更新所有引用）

3. **原则**：
   - 避免读取整个文件，使用符号级工具高效获取信息
   - 符号编辑优先于文件级编辑
   - 充分利用 LSP 提供的语义信息而非文本匹配
