# 端口清理增强功能实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 修复 `kill_processes_on_port` 函数，确保端口清理彻底可靠

**Architecture:** 增强现有函数，添加进程树杀灭、精确端口匹配、验证重试机制

**Tech Stack:** Python, subprocess, pytest, unittest.mock

---

## Task 1: 创建测试文件骨架

**Files:**
- Create: `tests/test_port_cleanup.py`

**Step 1: 创建测试文件**

```python
"""
端口清理功能测试

测试 kill_processes_on_port 函数的增强功能：
1. 进程树杀灭
2. 精确端口匹配
3. 验证和重试机制
"""
import pytest
from unittest.mock import patch, MagicMock, call
import subprocess


# 导入待测函数
from main import kill_processes_on_port, is_port_free, get_pids_on_port


class TestGetPidsOnPort:
    """测试获取端口占用进程的功能"""

    def test_get_pids_exact_port_match_windows(self):
        """测试 Windows 下精确端口匹配"""
        pass

    def test_get_pids_no_false_positive(self):
        """测试不会误匹配相似端口（如 8002 vs 18002）"""
        pass


class TestIsPortFree:
    """测试端口释放检测功能"""

    def test_port_is_free_when_no_process(self):
        """测试端口空闲时返回 True"""
        pass

    def test_port_is_not_free_when_process_exists(self):
        """测试端口被占用时返回 False"""
        pass


class TestKillProcessesOnPort:
    """测试进程杀灭功能"""

    def test_kill_with_process_tree_windows(self):
        """测试 Windows 下杀灭进程树（/T 参数）"""
        pass

    def test_retry_on_failure(self):
        """测试失败时重试机制"""
        pass

    def test_verify_port_released(self):
        """测试杀灭后验证端口释放"""
        pass
```

**Step 2: 运行测试确认导入失败**

Run: `uv run pytest tests/test_port_cleanup.py -v`
Expected: FAIL - 函数 `is_port_free`, `get_pids_on_port` 不存在

---

## Task 2: 实现精确端口匹配（get_pids_on_port）

**Files:**
- Modify: `main.py:1696` - 添加 `get_pids_on_port` 函数
- Test: `tests/test_port_cleanup.py`

**Step 1: 写失败测试**

```python
class TestGetPidsOnPort:
    """测试获取端口占用进程的功能"""

    @patch('platform.system', return_value='Windows')
    @patch('subprocess.run')
    def test_get_pids_exact_port_match_windows(self, mock_run, mock_system):
        """测试 Windows 下精确端口匹配"""
        # 模拟 netstat 输出
        mock_run.return_value = MagicMock(
            stdout="""Active Connections

  Proto  Local Address          Foreign Address        State           PID
  TCP    0.0.0.0:8002           0.0.0.0:0              LISTENING       1234
  TCP    0.0.0.0:18002          0.0.0.0:0              LISTENING       5678
""",
            returncode=0
        )

        pids = get_pids_on_port(8002)

        # 只应返回 8002 的 PID，不应包含 18002
        assert 1234 in pids
        assert 5678 not in pids

    @patch('platform.system', return_value='Windows')
    @patch('subprocess.run')
    def test_get_pids_no_false_positive(self, mock_run, mock_system):
        """测试不会误匹配相似端口"""
        mock_run.return_value = MagicMock(
            stdout="""Active Connections

  Proto  Local Address          Foreign Address        State           PID
  TCP    0.0.0.0:18002          0.0.0.0:0              LISTENING       5678
  TCP    0.0.0.0:28002          0.0.0.0:0              LISTENING       9999
""",
            returncode=0
        )

        pids = get_pids_on_port(8002)

        # 端口 8002 没有被占用，应返回空
        assert len(pids) == 0
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_port_cleanup.py::TestGetPidsOnPort -v`
Expected: FAIL - `get_pids_on_port` not defined

**Step 3: 实现函数**

在 `main.py` 的 `kill_processes_on_port` 函数之前添加：

```python
def get_pids_on_port(port: int) -> set:
    """
    获取占用指定端口的进程 PID 集合

    使用精确正则匹配，避免误匹配相似端口

    Args:
        port: 要检查的端口号

    Returns:
        占用该端口的 PID 集合
    """
    import subprocess
    import platform
    import re

    system = platform.system()
    pids = set()

    try:
        if system == "Windows":
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                encoding="gbk",
                errors="ignore"
            )

            # 精确匹配端口：确保端口后面是空白或冒号，避免 8002 匹配到 18002
            pattern = re.compile(rf":{port}\s")

            for line in result.stdout.split("\n"):
                if pattern.search(line) and "LISTENING" in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = parts[-1]
                        if pid.isdigit():
                            pids.add(int(pid))
        else:
            # Linux/Mac: 使用 lsof
            result = subprocess.run(
                ["lsof", "-t", "-i", f":{port}"],
                capture_output=True,
                text=True
            )

            for pid in result.stdout.strip().split("\n"):
                if pid.isdigit():
                    pids.add(int(pid))

    except Exception as e:
        print(f"获取端口 {port} 的进程信息时出错: {e}")

    return pids
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_port_cleanup.py::TestGetPidsOnPort -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/test_port_cleanup.py main.py
git commit -m "feat(port-cleanup): 添加 get_pids_on_port 函数实现精确端口匹配"
```

---

## Task 3: 实现端口释放检测（is_port_free）

**Files:**
- Modify: `main.py` - 添加 `is_port_free` 函数
- Test: `tests/test_port_cleanup.py`

**Step 1: 写失败测试**

```python
class TestIsPortFree:
    """测试端口释放检测功能"""

    @patch('main.get_pids_on_port', return_value=set())
    def test_port_is_free_when_no_process(self, mock_get_pids):
        """测试端口空闲时返回 True"""
        assert is_port_free(8002) is True

    @patch('main.get_pids_on_port', return_value={1234})
    def test_port_is_not_free_when_process_exists(self, mock_get_pids):
        """测试端口被占用时返回 False"""
        assert is_port_free(8002) is False
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_port_cleanup.py::TestIsPortFree -v`
Expected: FAIL - `is_port_free` not defined

**Step 3: 实现函数**

```python
def is_port_free(port: int) -> bool:
    """
    检查端口是否已释放

    Args:
        port: 要检查的端口号

    Returns:
        True 如果端口空闲，False 如果被占用
    """
    return len(get_pids_on_port(port)) == 0
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_port_cleanup.py::TestIsPortFree -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/test_port_cleanup.py main.py
git commit -m "feat(port-cleanup): 添加 is_port_free 函数检测端口释放"
```

---

## Task 4: 实现进程树杀灭（增强 kill_processes_on_port）

**Files:**
- Modify: `main.py:1696-1763` - 重写 `kill_processes_on_port`
- Test: `tests/test_port_cleanup.py`

**Step 1: 写失败测试**

```python
class TestKillProcessesOnPort:
    """测试进程杀灭功能"""

    @patch('main.is_port_free', side_effect=[False, False, True])
    @patch('main.get_pids_on_port', return_value={1234})
    @patch('platform.system', return_value='Windows')
    @patch('subprocess.run')
    def test_kill_with_process_tree_windows(self, mock_run, mock_system, mock_get_pids, mock_is_free):
        """测试 Windows 下杀灭进程树（/T 参数）"""
        kill_processes_on_port(8002)

        # 验证 taskkill 使用了 /T 参数
        calls = mock_run.call_args_list
        taskkill_calls = [c for c in calls if 'taskkill' in str(c)]
        assert len(taskkill_calls) > 0

        # 检查包含 /T 参数
        for call_obj in taskkill_calls:
            args = call_obj[0][0]  # 第一个位置参数
            if 'taskkill' in args:
                assert '/T' in args, "taskkill 应包含 /T 参数以杀灭进程树"

    @patch('main.is_port_free', side_effect=[False, True])
    @patch('main.get_pids_on_port', return_value={1234})
    @patch('platform.system', return_value='Windows')
    @patch('subprocess.run')
    def test_verify_port_released(self, mock_run, mock_system, mock_get_pids, mock_is_free):
        """测试杀灭后验证端口释放"""
        kill_processes_on_port(8002)

        # 验证调用了 is_port_free 检查
        assert mock_is_free.called
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_port_cleanup.py::TestKillProcessesOnPort -v`
Expected: FAIL - 当前实现没有 /T 参数

**Step 3: 重写 kill_processes_on_port 函数**

```python
def kill_processes_on_port(port: int, max_retries: int = 3, retry_delay: float = 0.5) -> bool:
    """
    终止占用指定端口的进程（包括进程树）

    Args:
        port: 要清理的端口号
        max_retries: 最大重试次数
        retry_delay: 重试间隔（秒）

    Returns:
        True 如果成功清理，False 如果清理失败
    """
    import subprocess
    import platform
    import time

    system = platform.system()

    for attempt in range(max_retries):
        pids = get_pids_on_port(port)

        if not pids:
            print(f"端口 {port} 已空闲")
            return True

        try:
            if system == "Windows":
                for pid in pids:
                    try:
                        # 使用 /T 参数杀灭整个进程树
                        result = subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(pid)],
                            capture_output=True,
                            text=True
                        )
                        if result.returncode == 0:
                            print(f"已终止进程树 PID={pid} (端口 {port})")
                        else:
                            print(f"终止进程 {pid} 失败: {result.stderr}")
                    except Exception as e:
                        print(f"终止进程 {pid} 时出错: {e}")
            else:
                # Linux/Mac: 先尝试优雅关闭，再强制杀灭
                for pid in pids:
                    try:
                        # 获取子进程
                        children_result = subprocess.run(
                            ["pgrep", "-P", str(pid)],
                            capture_output=True,
                            text=True
                        )
                        child_pids = [int(p) for p in children_result.stdout.strip().split("\n") if p.isdigit()]

                        # 先杀子进程
                        for child_pid in child_pids:
                            subprocess.run(["kill", "-9", str(child_pid)], capture_output=True)

                        # 再杀主进程
                        subprocess.run(["kill", "-9", str(pid)], capture_output=True)
                        print(f"已终止进程树 PID={pid} (端口 {port})")
                    except Exception as e:
                        print(f"终止进程 {pid} 时出错: {e}")

            # 等待端口释放
            time.sleep(retry_delay)

            # 验证端口是否已释放
            if is_port_free(port):
                print(f"端口 {port} 已成功释放")
                return True
            else:
                print(f"端口 {port} 仍被占用，重试 {attempt + 1}/{max_retries}")

        except Exception as e:
            print(f"清理端口 {port} 时出错: {e}")

    print(f"警告: 未能完全清理端口 {port}")
    return False
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_port_cleanup.py::TestKillProcessesOnPort -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/test_port_cleanup.py main.py
git commit -m "feat(port-cleanup): 增强进程杀灭功能，支持进程树和验证重试"
```

---

## Task 5: 运行完整测试套件

**Step 1: 运行所有端口清理测试**

Run: `uv run pytest tests/test_port_cleanup.py -v`
Expected: 全部 PASS

**Step 2: 运行全项目测试确保无回归**

Run: `uv run pytest tests/ -v`
Expected: 全部 PASS（或已知的跳过/失败）

---

## Task 6: 验证实际效果

**Step 1: 手动测试**

1. 启动服务器: `uv run python main.py`
2. Ctrl+C 停止
3. 再次启动: `uv run python main.py`
4. 确认没有"端口被占用"错误

**Step 2: 最终 Commit**

```bash
git add -A
git commit -m "fix(port-cleanup): 修复端口清理不彻底问题

- 添加精确端口正则匹配，避免误匹配
- Windows 使用 /T 参数杀灭进程树
- 添加端口释放验证和重试机制
- 添加完整单元测试"
```

---

## 文件变更总结

| 文件 | 变更类型 | 说明 |
|------|----------|------|
| `main.py` | 修改 | 添加 3 个函数，重写 kill_processes_on_port |
| `tests/test_port_cleanup.py` | 新建 | 端口清理功能单元测试 |
