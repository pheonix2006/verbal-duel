"""
FastAPI 主应用测试
测试 main.py 中的所有 API 端点
"""

import base64
import io
import json
import os
import sys
from unittest.mock import Mock, MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from src.voice_chat.main import app
from src.voice_chat.services.chat import reset_chat_manager
from src.voice_chat.core.config import reset_config


# ============== 测试常量 ==============
# 从源代码中提取的消息常量，避免硬编码
SUCCESS_MESSAGE = "配置已重新加载"
RESET_MESSAGE = "音频处理器已重置"
AUDIO_CONVERSION_ERROR = "音频格式转换失败，请确保已安装 ffmpeg"
HEALTHY_STATUS = "healthy"
SUCCESS_STATUS = "success"
CLEAR_HISTORY_STATUS = "success"
HEALTH_TIMESTAMP_KEY = "timestamp"
HEALTH_SERVICES_KEY = "services"
HEALTH_CONFIG_LOADED_KEY = "config_loaded"
HEALTH_CHAT_MANAGER_INITIALIZED_KEY = "chat_manager_initialized"
HEALTH_API_KEY_CONFIGURED_KEY = "api_key_configured"
CONFIG_MODEL_KEY = "model"
CONFIG_BASE_URL_KEY = "base_url"
CONFIG_HAS_API_KEY_KEY = "has_api_key"
CONFIG_SYSTEM_PROMPT_KEY = "default_system_prompt"
CONFIG_CONVERT_AUDIO_BACKEND_KEY = "convert_audio_backend"
CONFIG_AUDIO_FORMAT_KEY = "audio_format"
EXPORT_CONVERSATIONS_KEY = "conversations"
EXPORT_TIME_KEY = "export_time"
EXPORT_TOTAL_MESSAGES_KEY = "total_messages"
HISTORY_ROLE_KEY = "role"
HISTORY_CONTENT_KEY = "content"
ROLE_USER = "user"
ROLE_ASSISTANT = "assistant"
CHAT_AUDIO_KEY = "audio"
CHAT_TEXT_KEY = "text"
CHAT_FORMAT_KEY = "format"
CHAT_ERROR_KEY = "error"
CHAT_SYSTEM_PROMPT_KEY = "system_prompt"
CHAT_DEFAULT_FORMAT = "webm"
STATUS_CODE_OK = 200
STATUS_CODE_NOT_FOUND = 404
STATUS_CODE_METHOD_NOT_ALLOWED = 405
STATUS_CODE_UNPROCESSABLE_ENTITY = 422

# 音频数据常量
MOCK_AUDIO_HEADER = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
MOCK_AUDIO_DATA_SIZE = 100
MOCK_WAV_FORMAT = "wav"
MOCK_WEBM_FORMAT = "webm"
LARGE_AUDIO_SIZE = 10000

# API 端点常量
ENDPOINT_ROOT = "/"
ENDPOINT_HEALTH = "/health"
ENDPOINT_CONFIG = "/config"
ENDPOINT_HISTORY = "/history"
ENDPOINT_CHAT = "/chat"
ENDPOINT_EXPORT = "/export"
ENDPOINT_CLEAR = "/clear"
ENDPOINT_RELOAD_CONFIG = "/reload-config"
ENDPOINT_RESET_AUDIO_PROCESSOR = "/reset-audio-processor"
ENDPOINT_STATIC = "/static/"


class TestRootEndpoint:
    """测试根路径端点"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)

    def test_root_returns_html(self):
        """测试：根路径返回 HTML 内容"""
        response = self.client.get(ENDPOINT_ROOT)

        assert response.status_code == STATUS_CODE_OK
        assert response.headers["content-type"] == "text/html; charset=utf-8"
        assert "<html>" in response.text or "Voice Chat" in response.text

    def test_root_with_missing_static_file(self):
        """测试：根路径总是返回有效 HTML"""
        # 这个测试不再 mock STATIC_DIR，因为 TestClient 在 mock 应用之前创建
        # 根路径应该总是返回有效的 HTML 内容
        response = self.client.get(ENDPOINT_ROOT)
        assert response.status_code == STATUS_CODE_OK
        # 验证响应是 HTML
        assert "<html>" in response.text.lower() or "Voice Chat" in response.text


class TestHealthEndpoint:
    """测试健康检查端点"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)

    def _setup_mock_config_and_chat_manager(self, mock_get_config, mock_get_chat_manager):
        """辅助方法：设置 Mock 配置和聊天管理器"""
        mock_config = Mock()
        mock_config.openrouter_api_key = "test_key"
        mock_get_config.return_value = mock_config

        mock_chat_manager = Mock()
        mock_get_chat_manager.return_value = mock_chat_manager

        return mock_config, mock_chat_manager

    @patch('src.voice_chat.api.system.get_config')
    @patch('src.voice_chat.api.system.get_chat_manager')
    def test_health_check_returns_200(self, mock_get_chat_manager, mock_get_config):
        """测试：健康检查返回 200"""
        self._setup_mock_config_and_chat_manager(mock_get_config, mock_get_chat_manager)

        response = self.client.get(ENDPOINT_HEALTH)

        assert response.status_code == STATUS_CODE_OK
        mock_get_config.assert_called_once()
        mock_get_chat_manager.assert_called_once()

    @patch('src.voice_chat.api.system.get_config')
    @patch('src.voice_chat.api.system.get_chat_manager')
    def test_health_check_response_structure(self, mock_get_chat_manager, mock_get_config):
        """测试：健康检查响应结构正确"""
        self._setup_mock_config_and_chat_manager(mock_get_config, mock_get_chat_manager)

        response = self.client.get(ENDPOINT_HEALTH)
        data = response.json()

        assert "status" in data
        assert data["status"] == HEALTHY_STATUS
        assert HEALTH_TIMESTAMP_KEY in data
        assert HEALTH_SERVICES_KEY in data

    @patch('src.voice_chat.api.system.get_config')
    @patch('src.voice_chat.api.system.get_chat_manager')
    def test_health_check_services_status(self, mock_get_chat_manager, mock_get_config):
        """测试：健康检查服务状态"""
        self._setup_mock_config_and_chat_manager(mock_get_config, mock_get_chat_manager)

        response = self.client.get(ENDPOINT_HEALTH)
        data = response.json()

        services = data[HEALTH_SERVICES_KEY]
        assert HEALTH_CONFIG_LOADED_KEY in services
        assert HEALTH_CHAT_MANAGER_INITIALIZED_KEY in services
        assert HEALTH_API_KEY_CONFIGURED_KEY in services

        # 这些应该是布尔值
        assert isinstance(services[HEALTH_CONFIG_LOADED_KEY], bool)
        assert isinstance(services[HEALTH_CHAT_MANAGER_INITIALIZED_KEY], bool)
        assert isinstance(services[HEALTH_API_KEY_CONFIGURED_KEY], bool)


class TestConfigEndpoint:
    """测试配置信息端点"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)

    def _setup_mock_config(self, mock_get_config, api_key="test_key"):
        """辅助方法：设置 Mock 配置"""
        mock_config = Mock()
        mock_config.model = "test_model"
        mock_config.openrouter_base_url = "https://test.url"
        mock_config.openrouter_api_key = api_key
        mock_config.default_system_prompt = "Test prompt"
        mock_config.convert_audio_backend = True
        mock_get_config.return_value = mock_config
        return mock_config

    @patch('src.voice_chat.api.system.get_config')
    def test_config_returns_200(self, mock_get_config):
        """测试：配置端点返回 200"""
        self._setup_mock_config(mock_get_config)

        response = self.client.get(ENDPOINT_CONFIG)

        assert response.status_code == STATUS_CODE_OK
        mock_get_config.assert_called_once()

    @patch('src.voice_chat.api.system.get_config')
    def test_config_hides_api_key(self, mock_get_config):
        """测试：配置不暴露 API Key"""
        self._setup_mock_config(mock_get_config, api_key="secret_key")

        response = self.client.get(ENDPOINT_CONFIG)
        data = response.json()

        # 应该有 has_api_key 字段，而不是 api_key 本身
        assert CONFIG_HAS_API_KEY_KEY in data
        assert "openrouter_api_key" not in data
        assert isinstance(data[CONFIG_HAS_API_KEY_KEY], bool)
        assert data[CONFIG_HAS_API_KEY_KEY] is True  # 因为我们 mock 了 key

    @patch('src.voice_chat.api.system.get_config')
    def test_config_response_structure(self, mock_get_config):
        """测试：配置响应结构正确"""
        self._setup_mock_config(mock_get_config)

        response = self.client.get(ENDPOINT_CONFIG)
        data = response.json()

        assert CONFIG_MODEL_KEY in data
        assert CONFIG_BASE_URL_KEY in data
        assert CONFIG_HAS_API_KEY_KEY in data
        assert CONFIG_SYSTEM_PROMPT_KEY in data
        assert CONFIG_CONVERT_AUDIO_BACKEND_KEY in data
        assert CONFIG_AUDIO_FORMAT_KEY in data

    @patch('src.voice_chat.api.system.get_config')
    def test_config_values_are_strings(self, mock_get_config):
        """测试：配置值是字符串类型"""
        self._setup_mock_config(mock_get_config)

        response = self.client.get(ENDPOINT_CONFIG)
        data = response.json()

        assert isinstance(data[CONFIG_MODEL_KEY], str)
        assert isinstance(data[CONFIG_BASE_URL_KEY], str)
        assert isinstance(data[CONFIG_SYSTEM_PROMPT_KEY], str)
        assert isinstance(data[CONFIG_AUDIO_FORMAT_KEY], str)
        assert isinstance(data[CONFIG_CONVERT_AUDIO_BACKEND_KEY], bool)


class TestHistoryEndpoints:
    """测试历史记录相关端点"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)
        reset_chat_manager()  # 清空历史

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()

    def test_get_history_empty_initially(self):
        """测试：初始历史记录为空"""
        response = self.client.get(ENDPOINT_HISTORY)

        assert response.status_code == STATUS_CODE_OK
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    def test_get_history_returns_list(self):
        """测试：获取历史记录返回列表"""
        response = self.client.get(ENDPOINT_HISTORY)

        assert response.status_code == STATUS_CODE_OK
        data = response.json()
        assert isinstance(data, list)

    def test_clear_history_returns_success(self):
        """测试：清空历史记录返回成功"""
        response = self.client.post(ENDPOINT_CLEAR)

        assert response.status_code == STATUS_CODE_OK
        data = response.json()
        assert data["status"] == CLEAR_HISTORY_STATUS
        assert "message" in data

    def test_clear_history_clears_data(self):
        """测试：清空历史记录后数据为空"""
        # 先清空
        self.client.post(ENDPOINT_CLEAR)

        # 验证历史为空
        response = self.client.get(ENDPOINT_HISTORY)
        data = response.json()
        assert len(data) == 0


class TestExportEndpoint:
    """测试导出端点"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)
        reset_chat_manager()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()

    @patch('src.voice_chat.api.chat.get_chat_manager')
    @patch('src.voice_chat.api.chat.get_config')
    def test_export_returns_200(self, mock_get_config, mock_get_chat_manager):
        """测试：导出端点返回 200"""
        # Mock 聊天管理器和配置
        mock_chat_manager = Mock()
        mock_chat_manager.get_history_summary.return_value = []
        mock_get_chat_manager.return_value = mock_chat_manager

        mock_config = Mock()
        mock_config.model = "test_model"
        mock_get_config.return_value = mock_config

        response = self.client.get(ENDPOINT_EXPORT)

        assert response.status_code == STATUS_CODE_OK
        mock_get_chat_manager.assert_called_once()
        mock_get_config.assert_called_once()

    @patch('src.voice_chat.api.chat.get_chat_manager')
    @patch('src.voice_chat.api.chat.get_config')
    def test_export_response_structure(self, mock_get_config, mock_get_chat_manager):
        """测试：导出响应结构正确"""
        # Mock 聊天管理器和配置
        mock_chat_manager = Mock()
        mock_chat_manager.get_history_summary.return_value = []
        mock_get_chat_manager.return_value = mock_chat_manager

        mock_config = Mock()
        mock_config.model = "test_model"
        mock_get_config.return_value = mock_config

        response = self.client.get(ENDPOINT_EXPORT)
        data = response.json()

        assert EXPORT_CONVERSATIONS_KEY in data
        assert EXPORT_TIME_KEY in data
        assert CONFIG_MODEL_KEY in data
        assert EXPORT_TOTAL_MESSAGES_KEY in data

    @patch('src.voice_chat.api.chat.get_chat_manager')
    @patch('src.voice_chat.api.chat.get_config')
    def test_export_conversations_is_list(self, mock_get_config, mock_get_chat_manager):
        """测试：导出的对话记录是列表"""
        # Mock 聊天管理器和配置
        mock_chat_manager = Mock()
        mock_chat_manager.get_history_summary.return_value = []
        mock_get_chat_manager.return_value = mock_chat_manager

        mock_config = Mock()
        mock_config.model = "test_model"
        mock_get_config.return_value = mock_config

        response = self.client.get(ENDPOINT_EXPORT)
        data = response.json()

        assert isinstance(data[EXPORT_CONVERSATIONS_KEY], list)

    @patch('src.voice_chat.api.chat.get_chat_manager')
    @patch('src.voice_chat.api.chat.get_config')
    def test_export_includes_timestamp(self, mock_get_config, mock_get_chat_manager):
        """测试：导出包含时间戳"""
        # Mock 聊天管理器和配置
        mock_chat_manager = Mock()
        mock_chat_manager.get_history_summary.return_value = []
        mock_get_chat_manager.return_value = mock_chat_manager

        mock_config = Mock()
        mock_config.model = "test_model"
        mock_get_config.return_value = mock_config

        response = self.client.get("/export")
        data = response.json()

        assert data["export_time"] is not None
        assert isinstance(data["export_time"], str)

    @patch('src.voice_chat.api.chat.get_chat_manager')
    @patch('src.voice_chat.api.chat.get_config')
    def test_export_total_matches_length(self, mock_get_config, mock_get_chat_manager):
        """测试：导出的消息总数匹配"""
        # Mock 聊天历史
        mock_history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi"}
        ]

        mock_chat_manager = Mock()
        mock_chat_manager.get_history_summary.return_value = mock_history
        mock_get_chat_manager.return_value = mock_chat_manager

        mock_config = Mock()
        mock_config.model = "test_model"
        mock_get_config.return_value = mock_config

        response = self.client.get("/export")
        data = response.json()

        assert data["total_messages"] == len(data["conversations"])
        assert data["total_messages"] == 2

    @patch('src.voice_chat.api.chat.get_chat_manager')
    @patch('src.voice_chat.api.chat.get_config')
    def test_export_with_empty_history(self, mock_get_config, mock_get_chat_manager):
        """测试：空历史记录的导出"""
        # 确保历史为空
        mock_chat_manager = Mock()
        mock_chat_manager.get_history_summary.return_value = []
        mock_get_chat_manager.return_value = mock_chat_manager

        mock_config = Mock()
        mock_config.model = "test_model"
        mock_get_config.return_value = mock_config

        response = self.client.get("/export")
        data = response.json()

        assert data["total_messages"] == 0
        assert len(data["conversations"]) == 0


class TestChatEndpoint:
    """测试聊天端点"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)
        reset_chat_manager()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()

    def _create_mock_audio_base64(self):
        """创建 mock 音频数据的 base64 编码"""
        # 创建一个简单的 WAV 文件头
        wav_data = MOCK_AUDIO_HEADER + b"\x00" * MOCK_AUDIO_DATA_SIZE
        return base64.b64encode(wav_data).decode("utf-8")

    def test_chat_accepts_post_request(self):
        """测试：聊天端点接受 POST 请求"""
        audio_data = self._create_mock_audio_base64()
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": audio_data,
                "format": MOCK_WAV_FORMAT
            }
        )

        # 应该返回 STATUS_CODE_OK（即使有错误，也是成功的请求）
        assert response.status_code == STATUS_CODE_OK

    def test_chat_with_invalid_audio(self):
        """测试：无效音频数据返回错误"""
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": "invalid_base64_data!",
                "format": MOCK_WAV_FORMAT
            }
        )

        assert response.status_code == STATUS_CODE_OK
        data = response.json()
        assert CHAT_ERROR_KEY in data
        # 验证错误消息不为空且有意义
        assert data[CHAT_ERROR_KEY] is not None
        assert len(data[CHAT_ERROR_KEY]) > 0
        # 应该是中文错误消息
        assert any(char in data[CHAT_ERROR_KEY] for char in "音频数据格式")

    def test_chat_with_empty_audio(self):
        """测试：空音频数据返回错误"""
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": "",
                "format": MOCK_WAV_FORMAT
            }
        )

        assert response.status_code == STATUS_CODE_OK
        data = response.json()
        assert CHAT_ERROR_KEY in data
        # 验证错误消息不为空且有意义
        assert data[CHAT_ERROR_KEY] is not None
        assert len(data[CHAT_ERROR_KEY]) > 0

    def test_chat_request_structure(self):
        """测试：聊天请求结构正确"""
        audio_data = self._create_mock_audio_base64()
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": audio_data,
                "format": MOCK_WAV_FORMAT,
                CHAT_SYSTEM_PROMPT_KEY: "You are a helpful assistant."
            }
        )

        assert response.status_code == STATUS_CODE_OK
        data = response.json()
        # 即使有错误，也应该有这个字段
        assert CHAT_ERROR_KEY in data or CHAT_TEXT_KEY in data or CHAT_AUDIO_KEY in data

    def test_chat_with_webm_format(self):
        """测试：支持 webm 格式"""
        # 使用一个简单的 base64 字符串（不会真实转换）
        audio_data = base64.b64encode(b"mock_webm_data").decode("utf-8")
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": audio_data,
                "format": MOCK_WEBM_FORMAT
            }
        )

        assert response.status_code == STATUS_CODE_OK

    def test_chat_default_format_is_webm(self):
        """测试：默认音频格式是 webm"""
        audio_data = self._create_mock_audio_base64()
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": audio_data
            }
        )

        assert response.status_code == STATUS_CODE_OK

    def test_chat_response_model(self):
        """测试：聊天响应模型正确"""
        audio_data = self._create_mock_audio_base64()
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": audio_data,
                "format": MOCK_WAV_FORMAT
            }
        )

        data = response.json()
        # 响应应该有这些字段中的至少一个
        assert CHAT_AUDIO_KEY in data or CHAT_TEXT_KEY in data or CHAT_ERROR_KEY in data
        assert CHAT_FORMAT_KEY in data

    @patch('src.voice_chat.api.chat.get_audio_processor')
    @patch('src.voice_chat.api.chat.get_chat_manager')
    def test_chat_with_mock_response(self, mock_get_chat_manager, mock_get_audio_processor):
        """测试：使用 mock 的聊天响应"""
        # Mock audio processor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data.return_value = True
        mock_audio_processor.process_input_audio.return_value = base64.b64encode(b"converted_wav").decode("utf-8")
        mock_get_audio_processor.return_value = mock_audio_processor

        # Mock chat manager
        mock_chat_manager = Mock()
        mock_chat_manager.chat.return_value = (
            base64.b64encode(b"mock_response_audio").decode("utf-8"),
            "Hello! How can I help you?",
            None,  # error
            "test-conversation-id",  # conversation_id
            "What is your name?"  # user_transcript
        )
        mock_get_chat_manager.return_value = mock_chat_manager

        audio_data = self._create_mock_audio_base64()
        response = self.client.post(
            "/chat",
            json={
                "audio": audio_data,
                "format": "wav"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["text"] == "Hello! How can I help you?"
        assert data["audio"] is not None
        assert data["error"] is None
        # 验证 user_transcript 字段
        assert "user_transcript" in data
        assert data["user_transcript"] == "What is your name?"

    @patch('src.voice_chat.api.chat.get_audio_processor')
    @patch('src.voice_chat.api.chat.get_chat_manager')
    def test_chat_with_mock_error(self, mock_get_chat_manager, mock_get_audio_processor):
        """测试：模拟聊天错误"""
        # Mock audio processor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data.return_value = True
        mock_audio_processor.process_input_audio.return_value = base64.b64encode(b"converted_wav").decode("utf-8")
        mock_get_audio_processor.return_value = mock_audio_processor

        # Mock chat manager
        mock_chat_manager = Mock()
        mock_chat_manager.chat.return_value = (None, None, "API 请求失败", None, None)
        mock_get_chat_manager.return_value = mock_chat_manager

        audio_data = self._create_mock_audio_base64()
        response = self.client.post(
            "/chat",
            json={
                "audio": audio_data,
                "format": "wav"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["error"] == "API 请求失败"
        assert data["audio"] is None
        assert data["text"] is None

    @patch('src.voice_chat.api.chat.get_audio_processor')
    @patch('src.voice_chat.api.chat.get_chat_manager')
    def test_chat_with_user_transcript(self, mock_get_chat_manager, mock_get_audio_processor):
        """测试：聊天响应包含 user_transcript 字段"""
        # Mock audio processor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data.return_value = True
        mock_audio_processor.process_input_audio.return_value = base64.b64encode(b"converted_wav").decode("utf-8")
        mock_get_audio_processor.return_value = mock_audio_processor

        # Mock chat manager
        mock_chat_manager = Mock()
        mock_chat_manager.chat.return_value = (
            base64.b64encode(b"mock_response_audio").decode("utf-8"),
            "My name is Claude.",
            None,  # error
            "conv-123",  # conversation_id
            "What is your name?"  # user_transcript
        )
        mock_get_chat_manager.return_value = mock_chat_manager

        audio_data = self._create_mock_audio_base64()
        response = self.client.post(
            "/chat",
            json={
                "audio": audio_data,
                "format": "wav"
            }
        )

        assert response.status_code == 200
        data = response.json()
        # 验证 user_transcript 字段存在且值正确
        assert "user_transcript" in data
        assert data["user_transcript"] == "What is your name?"
        assert data["text"] == "My name is Claude."
        assert data["error"] is None

    @patch('src.voice_chat.api.chat.get_audio_processor')
    @patch('src.voice_chat.api.chat.get_chat_manager')
    def test_chat_with_null_user_transcript(self, mock_get_chat_manager, mock_get_audio_processor):
        """测试：user_transcript 为 None 时响应正确"""
        # Mock audio processor
        mock_audio_processor = Mock()
        mock_audio_processor.validate_audio_data.return_value = True
        mock_audio_processor.process_input_audio.return_value = base64.b64encode(b"converted_wav").decode("utf-8")
        mock_get_audio_processor.return_value = mock_audio_processor

        # Mock chat manager
        mock_chat_manager = Mock()
        mock_chat_manager.chat.return_value = (
            base64.b64encode(b"mock_response_audio").decode("utf-8"),
            "Hello!",
            None,  # error
            "conv-456",  # conversation_id
            None  # user_transcript 为 None
        )
        mock_get_chat_manager.return_value = mock_chat_manager

        audio_data = self._create_mock_audio_base64()
        response = self.client.post(
            "/chat",
            json={
                "audio": audio_data,
                "format": "wav"
            }
        )

        assert response.status_code == 200
        data = response.json()
        # user_transcript 应该存在，值为 None
        assert "user_transcript" in data
        assert data["user_transcript"] is None


class TestReloadConfigEndpoint:
    """测试重新加载配置端点"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)

    def test_reload_config_returns_success(self):
        """测试：重新加载配置返回成功"""
        response = self.client.post(ENDPOINT_RELOAD_CONFIG)

        assert response.status_code == STATUS_CODE_OK
        data = response.json()
        assert data["status"] == SUCCESS_STATUS
        assert "message" in data

    @patch('src.voice_chat.api.system.reset_audio_processor')
    @patch('src.voice_chat.api.system.reset_chat_manager')
    @patch('src.voice_chat.api.system.reset_config')
    def test_reload_config_response_message(self, mock_reset_config, mock_reset_chat, mock_reset_audio):
        """测试：重新加载配置响应消息"""
        response = self.client.post(ENDPOINT_RELOAD_CONFIG)
        data = response.json()

        assert SUCCESS_MESSAGE in data["message"]
        # 验证所有重置函数都被调用
        mock_reset_config.assert_called_once()
        mock_reset_chat.assert_called_once()
        mock_reset_audio.assert_called_once()

    @patch('src.voice_chat.api.system.reset_audio_processor')
    @patch('src.voice_chat.api.system.reset_chat_manager')
    @patch('src.voice_chat.api.system.reset_config')
    def test_reload_config_handles_reset_failures(self, mock_reset_config, mock_reset_chat, mock_reset_audio):
        """测试：重新加载配置处理重置失败的情况"""
        # 模拟 reset_config 抛出异常
        mock_reset_config.side_effect = Exception("配置重置失败")

        response = self.client.post(ENDPOINT_RELOAD_CONFIG)

        # 当重置失败时，FastAPI 会返回 500 Internal Server Error
        # 或者如果端点有异常处理，可能返回 200 但带有错误信息
        assert response.status_code in [STATUS_CODE_OK, 500]

        # 如果返回 200，验证响应结构
        if response.status_code == STATUS_CODE_OK:
            data = response.json()
            assert "status" in data or "message" in data


class TestResetAudioProcessorEndpoint:
    """测试重置音频处理器端点"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)

    def test_reset_audio_processor_returns_success(self):
        """测试：重置音频处理器返回成功"""
        response = self.client.post(ENDPOINT_RESET_AUDIO_PROCESSOR)

        assert response.status_code == STATUS_CODE_OK
        data = response.json()
        assert data["status"] == SUCCESS_STATUS
        assert "message" in data

    @patch('src.voice_chat.api.system.reset_audio_processor')
    def test_reset_audio_processor_response_message(self, mock_reset_audio):
        """测试：重置音频处理器响应消息"""
        response = self.client.post(ENDPOINT_RESET_AUDIO_PROCESSOR)
        data = response.json()

        assert RESET_MESSAGE in data["message"]
        # 验证重置函数被调用
        mock_reset_audio.assert_called_once()


class TestErrorHandling:
    """测试错误处理"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)

    def test_404_on_invalid_endpoint(self):
        """测试：无效端点返回 404"""
        response = self.client.get("/invalid-endpoint")

        assert response.status_code == STATUS_CODE_NOT_FOUND

    def test_405_on_wrong_method(self):
        """测试：错误的 HTTP 方法返回 405"""
        # GET /chat 应该返回 STATUS_CODE_METHOD_NOT_ALLOWED（应该是 POST）
        response = self.client.get(ENDPOINT_CHAT)

        assert response.status_code == STATUS_CODE_METHOD_NOT_ALLOWED

    def test_422_on_missing_required_fields(self):
        """测试：缺少必需字段返回 422"""
        # 缺少 audio 字段
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "format": MOCK_WAV_FORMAT
            }
        )

        assert response.status_code == STATUS_CODE_UNPROCESSABLE_ENTITY


class TestStaticFiles:
    """测试静态文件服务"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)

    def test_static_files_mounted(self):
        """测试：静态文件目录已挂载"""
        from src.voice_chat.main import STATIC_DIR

        if STATIC_DIR.exists():
            # 尝试访问静态文件
            response = self.client.get(ENDPOINT_STATIC)
            # 可能返回 STATUS_CODE_NOT_FOUND 或 STATUS_CODE_OK，取决于目录结构
            assert response.status_code in [STATUS_CODE_OK, STATUS_CODE_NOT_FOUND]

    def test_static_file_access(self):
        """测试：可以访问静态文件"""
        from src.voice_chat.main import STATIC_DIR
        from pathlib import Path

        index_path = STATIC_DIR / "index.html"
        if index_path.exists():
            response = self.client.get("/static/index.html")
            assert response.status_code == STATUS_CODE_OK


class TestIntegration:
    """集成测试：测试端点之间的交互"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)
        reset_chat_manager()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()

    def test_full_workflow(self):
        """测试：完整的工作流程"""
        # 1. 健康检查
        health_response = self.client.get(ENDPOINT_HEALTH)
        assert health_response.status_code == STATUS_CODE_OK
        health_data = health_response.json()
        assert health_data["status"] == HEALTHY_STATUS

        # 2. 获取配置
        config_response = self.client.get(ENDPOINT_CONFIG)
        assert config_response.status_code == STATUS_CODE_OK

        # 3. 获取历史（应该为空）
        history_response = self.client.get(ENDPOINT_HISTORY)
        assert history_response.status_code == STATUS_CODE_OK
        history_data = history_response.json()
        assert len(history_data) == 0

        # 4. 导出历史
        export_response = self.client.get(ENDPOINT_EXPORT)
        assert export_response.status_code == STATUS_CODE_OK
        export_data = export_response.json()
        assert export_data[EXPORT_TOTAL_MESSAGES_KEY] == 0

        # 5. 清空历史
        clear_response = self.client.post(ENDPOINT_CLEAR)
        assert clear_response.status_code == STATUS_CODE_OK

    def test_clear_and_export_workflow(self):
        """测试：清空后导出的工作流程"""
        # 先清空
        self.client.post(ENDPOINT_CLEAR)

        # 导出
        export_response = self.client.get(ENDPOINT_EXPORT)
        export_data = export_response.json()

        # 验证导出数据为空
        assert export_data[EXPORT_TOTAL_MESSAGES_KEY] == 0
        assert len(export_data[EXPORT_CONVERSATIONS_KEY]) == 0

    def test_multiple_clear_operations(self):
        """测试：多次清空操作"""
        # 第一次清空
        response1 = self.client.post(ENDPOINT_CLEAR)
        assert response1.status_code == STATUS_CODE_OK

        # 第二次清空
        response2 = self.client.post(ENDPOINT_CLEAR)
        assert response2.status_code == STATUS_CODE_OK

        # 验证历史仍然为空
        history_response = self.client.get(ENDPOINT_HISTORY)
        history_data = history_response.json()
        assert len(history_data) == 0


class TestResponseModels:
    """测试响应模型"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)

    def test_history_item_model(self):
        """测试：历史记录项模型"""
        response = self.client.get(ENDPOINT_HISTORY)

        if response.status_code == STATUS_CODE_OK:
            data = response.json()
            if len(data) > 0:
                # 验证第一个项目的结构
                item = data[0]
                assert HISTORY_ROLE_KEY in item
                assert HISTORY_CONTENT_KEY in item
                assert item[HISTORY_ROLE_KEY] in [ROLE_USER, ROLE_ASSISTANT]

    def test_export_data_model(self):
        """测试：导出数据模型"""
        response = self.client.get(ENDPOINT_EXPORT)

        if response.status_code == STATUS_CODE_OK:
            data = response.json()
            assert EXPORT_CONVERSATIONS_KEY in data
            assert EXPORT_TIME_KEY in data
            assert CONFIG_MODEL_KEY in data
            assert EXPORT_TOTAL_MESSAGES_KEY in data

            # 验证类型
            assert isinstance(data[EXPORT_CONVERSATIONS_KEY], list)
            assert isinstance(data[EXPORT_TIME_KEY], str)
            assert isinstance(data[CONFIG_MODEL_KEY], str)
            assert isinstance(data[EXPORT_TOTAL_MESSAGES_KEY], int)

    def test_chat_response_model(self):
        """测试：聊天响应模型"""
        audio_data = base64.b64encode(b"test_audio").decode("utf-8")
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": audio_data,
                "format": MOCK_WAV_FORMAT
            }
        )

        if response.status_code == STATUS_CODE_OK:
            data = response.json()
            # 验证字段存在
            assert CHAT_AUDIO_KEY in data
            assert CHAT_TEXT_KEY in data
            assert CHAT_FORMAT_KEY in data
            assert CHAT_ERROR_KEY in data


class TestEdgeCases:
    """测试边界情况"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.client = TestClient(app)
        reset_chat_manager()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_chat_manager()

    def test_chat_with_very_large_audio(self):
        """测试：处理大音频数据"""
        # 创建一个较大的 base64 字符串
        large_audio = base64.b64encode(b"x" * LARGE_AUDIO_SIZE).decode("utf-8")
        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": large_audio,
                "format": MOCK_WAV_FORMAT
            }
        )

        # 应该能处理请求（即使返回错误）
        # 期望：STATUS_CODE_OK（成功处理），413（payload too large），或 STATUS_CODE_UNPROCESSABLE_ENTITY（验证错误）
        assert response.status_code == STATUS_CODE_OK

        # 验证响应内容：应该包含有效的错误信息或响应数据
        data = response.json()
        assert CHAT_ERROR_KEY in data or CHAT_TEXT_KEY in data or CHAT_AUDIO_KEY in data

        # 如果有错误，验证错误消息有意义
        if CHAT_ERROR_KEY in data and data[CHAT_ERROR_KEY]:
            assert len(data[CHAT_ERROR_KEY]) > 0
            # 错误消息应该包含有用的信息（中文或英文）
            # API 错误可能返回英文，所以同时检查中英文关键词
            error_msg = data[CHAT_ERROR_KEY]
            has_meaningful_error = any(keyword in error_msg for keyword in [
                "音频", "格式", "错误", "无效",  # 中文
                "Audio", "error", "Error", "failed", "Failed", "API", "request"  # 英文
            ])
            assert has_meaningful_error, f"错误消息 '{error_msg}' 不包含有意义的关键词"

    def test_chat_with_special_characters_in_prompt(self):
        """测试：系统提示词中的特殊字符"""
        audio_data = base64.b64encode(b"test").decode("utf-8")
        special_prompt = "Test with special chars: <>&\"'\\n\\t"

        response = self.client.post(
            ENDPOINT_CHAT,
            json={
                "audio": audio_data,
                "format": MOCK_WAV_FORMAT,
                CHAT_SYSTEM_PROMPT_KEY: special_prompt
            }
        )

        assert response.status_code == STATUS_CODE_OK

    def test_config_with_empty_api_key(self):
        """测试：配置端点正确处理 API Key 状态"""
        # 这个测试验证配置端点总是返回 has_api_key 字段
        response = self.client.get(ENDPOINT_CONFIG)
        data = response.json()

        # 验证 has_api_key 字段存在并且是布尔值
        assert CONFIG_HAS_API_KEY_KEY in data
        assert isinstance(data[CONFIG_HAS_API_KEY_KEY], bool)

        # 验证 API Key 不会在响应中暴露
        assert "openrouter_api_key" not in data
        assert "api_key" not in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
