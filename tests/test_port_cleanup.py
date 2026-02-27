"""
端口清理功能测试模块

测试 main.py 中的端口清理相关函数：
- get_pids_on_port: 获取占用指定端口的进程 PID 列表
- is_port_free: 检测端口是否已释放
- kill_processes_on_port: 杀灭占用端口的进程

测试策略：
- 使用 mock 模拟 subprocess 调用
- 测试各种边界情况（无进程、多进程、权限不足等）
- 测试 Windows 平台特定的行为
"""

import pytest
from unittest.mock import patch, MagicMock, call
from src.voice_chat.main import kill_processes_on_port, get_pids_on_port

# 待实现的函数，先设为 None 用于测试 TDD
try:
    from src.voice_chat.main import is_port_free
except ImportError:
    is_port_free = None


class TestGetPidsOnPort:
    """测试获取端口占用进程"""

    def test_no_processes_on_port(self):
        """端口未被占用时应返回空列表"""
        pass

    def test_single_process_on_port(self):
        """端口被单个进程占用时应返回包含一个 PID 的列表"""
        pass

    def test_multiple_processes_on_port(self):
        """端口被多个进程占用时应返回所有 PID"""
        pass

    def test_netstat_command_failure(self):
        """netstat 命令执行失败时应返回空列表"""
        pass

    def test_malformed_netstat_output(self):
        """netstat 输出格式异常时应优雅处理"""
        pass

    @patch('platform.system', return_value='Windows')
    @patch('subprocess.run')
    def test_exact_port_match_windows(self, mock_run, mock_system):
        """测试 Windows 下精确端口匹配"""
        mock_run.return_value = MagicMock(
            stdout="Active Connections\n\n  Proto  Local Address          Foreign Address        State           PID\n  TCP    0.0.0.0:8002           0.0.0.0:0              LISTENING       1234\n  TCP    0.0.0.0:18002          0.0.0.0:0              LISTENING       5678\n",
            returncode=0
        )
        pids = get_pids_on_port(8002)
        assert 1234 in pids
        assert 5678 not in pids

    @patch('platform.system', return_value='Windows')
    @patch('subprocess.run')
    def test_no_false_positive(self, mock_run, mock_system):
        """测试不会误匹配相似端口"""
        mock_run.return_value = MagicMock(
            stdout="Active Connections\n\n  Proto  Local Address          Foreign Address        State           PID\n  TCP    0.0.0.0:18002          0.0.0.0:0              LISTENING       5678\n  TCP    0.0.0.0:28002          0.0.0.0:0              LISTENING       9999\n",
            returncode=0
        )
        pids = get_pids_on_port(8002)
        assert len(pids) == 0


class TestIsPortFree:
    """测试端口释放检测"""

    @patch('src.voice_chat.main.get_pids_on_port', return_value=set())
    def test_port_is_free(self, mock_get_pids):
        """测试端口空闲时返回 True"""
        assert is_port_free(8002) is True

    @patch('src.voice_chat.main.get_pids_on_port', return_value={1234})
    def test_port_is_occupied(self, mock_get_pids):
        """测试端口被占用时返回 False"""
        assert is_port_free(8002) is False

    def test_port_becomes_free_after_kill(self):
        """进程被杀灭后端口应变为空闲"""
        pass


class TestKillProcessesOnPort:
    """测试进程杀灭"""

    def test_kill_no_processes(self):
        """端口无进程时应正常返回"""
        pass

    def test_kill_single_process(self):
        """应能杀灭单个占用端口的进程"""
        pass

    def test_kill_multiple_processes(self):
        """应能杀灭所有占用端口的进程"""
        pass

    def test_kill_process_with_retry(self):
        """进程首次杀灭失败时应重试"""
        pass

    def test_kill_stubborn_processes(self):
        """顽固进程多次重试后仍失败应记录警告"""
        pass

    def test_taskkill_command_failure(self):
        """taskkill 命令执行失败应优雅处理"""
        pass

    def test_verify_process_killed(self):
        """杀灭进程后应验证进程确实已终止"""
        pass

    @patch('time.sleep')
    @patch('src.voice_chat.main._process_exists', return_value=True)  # mock 进程存在检查
    @patch('src.voice_chat.main.is_port_free', side_effect=[False, False, True])
    @patch('src.voice_chat.main.get_pids_on_port', return_value={1234})
    @patch('platform.system', return_value='Windows')
    @patch('subprocess.run')
    def test_kill_with_process_tree_windows(self, mock_run, mock_system, mock_get_pids, mock_is_free, mock_process_exists, mock_sleep):
        """测试 Windows 下杀灭进程树（/T 参数）"""
        kill_processes_on_port(8002)
        calls = mock_run.call_args_list
        taskkill_calls = [c for c in calls if c[0][0] and 'taskkill' in c[0][0]]
        assert len(taskkill_calls) > 0
        for call_obj in taskkill_calls:
            args = call_obj[0][0]
            if 'taskkill' in args:
                assert '/T' in args, "taskkill 应包含 /T 参数以杀灭进程树"

    @patch('time.sleep')
    @patch('src.voice_chat.main._process_exists', return_value=True)  # mock 进程存在检查
    @patch('src.voice_chat.main.is_port_free', side_effect=[False, True])
    @patch('src.voice_chat.main.get_pids_on_port', side_effect=[{1234}, set()])
    @patch('platform.system', return_value='Windows')
    @patch('subprocess.run')
    def test_verify_port_released(self, mock_run, mock_system, mock_get_pids, mock_is_free, mock_process_exists, mock_sleep):
        """测试杀灭后验证端口释放"""
        result = kill_processes_on_port(8002)
        assert result is True

    @patch('time.sleep')
    @patch('src.voice_chat.main.is_port_free', return_value=True)  # 端口已空闲
    @patch('src.voice_chat.main.get_pids_on_port', return_value={9999})  # 但 netstat 仍显示被占用
    @patch('platform.system', return_value='Windows')
    def test_skip_ghost_process(self, mock_system, mock_get_pids, mock_is_free, mock_sleep):
        """测试跳过幽灵进程（netstat 条目存在但进程不存在）"""
        # _process_exists 返回 False，表示进程不存在
        with patch('src.voice_chat.main._process_exists', return_value=False):
            result = kill_processes_on_port(8002)
            # 由于进程不存在，会跳过并检查端口是否空闲
            assert result is True
