"""
配置模块测试
测试 Config 类和单例模式的功能
"""

import json
import os
import sys
from unittest.mock import Mock, patch, mock_open, MagicMock
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from src.voice_chat.core.config import Config, get_config, reset_config


# 测试常量
DEFAULT_API_KEY = ""
DEFAULT_MODEL = "openai/gpt-audio-mini"
DEFAULT_SYSTEM_PROMPT = "你是一个友好的英语对话伙伴，帮助用户练习英语口语。"
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
ENV_API_KEY = "test_env_api_key_12345"
FILE_API_KEY = "test_file_api_key_67890"


class TestConfigDefaults:
    """默认配置测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # Mock 文件不存在，使用默认配置
        self.patcher = patch('src.voice_chat.core.config.Path.exists', return_value=False)
        self.patcher.start()

    def teardown_method(self):
        """每个测试方法后的清理"""
        self.patcher.stop()
        reset_config()

    def test_default_api_key_empty(self):
        """测试：验证默认 API Key 为空字符串"""
        config = Config()
        assert config.openrouter_api_key == DEFAULT_API_KEY

    def test_default_model(self):
        """测试：验证默认 model 为 'openai/gpt-audio-mini'"""
        config = Config()
        assert config.model == DEFAULT_MODEL

    def test_default_system_prompt(self):
        """测试：验证默认系统提示词"""
        config = Config()
        assert config.default_system_prompt == DEFAULT_SYSTEM_PROMPT

    def test_default_base_url(self):
        """测试：验证默认 base_url 为 'https://openrouter.ai/api/v1'"""
        config = Config()
        assert config.openrouter_base_url == DEFAULT_BASE_URL


class TestConfigFromFile:
    """从文件加载配置测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_config()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_config()

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_load_from_valid_json(self, mock_exists):
        """测试：使用 Mock 文件加载有效配置"""
        valid_config = {
            "openrouter_api_key": FILE_API_KEY,
            "model": "custom-model",
            "default_system_prompt": "Custom system prompt",
            "openrouter_base_url": "https://custom.api/v1"
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(valid_config))):
            config = Config()

            assert config.openrouter_api_key == FILE_API_KEY
            assert config.model == "custom-model"
            assert config.default_system_prompt == "Custom system prompt"
            assert config.openrouter_base_url == "https://custom.api/v1"

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_load_with_missing_file(self, mock_exists):
        """测试：文件不存在时使用默认配置"""
        config = Config()

        assert config.openrouter_api_key == DEFAULT_API_KEY
        assert config.model == DEFAULT_MODEL
        assert config.default_system_prompt == DEFAULT_SYSTEM_PROMPT

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_load_with_invalid_json(self, mock_exists):
        """测试：JSON 格式错误时使用默认配置"""
        # Mock open 返回无效的 JSON
        invalid_json = "{invalid json content"

        with patch('builtins.open', mock_open(read_data=invalid_json)):
            config = Config()

            # 应该回退到默认配置
            assert config.openrouter_api_key == DEFAULT_API_KEY
            assert config.model == DEFAULT_MODEL
            assert config.default_system_prompt == DEFAULT_SYSTEM_PROMPT

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_load_with_io_error(self, mock_exists):
        """测试：IO 错误时使用默认配置"""
        # Mock open 抛出 IOError
        with patch('builtins.open', side_effect=IOError("Permission denied")):
            config = Config()

            # 应该回退到默认配置
            assert config.openrouter_api_key == DEFAULT_API_KEY
            assert config.model == DEFAULT_MODEL

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_load_partial_config(self, mock_exists):
        """测试：部分配置时，缺失项使用默认值"""
        partial_config = {
            "openrouter_api_key": FILE_API_KEY
            # 缺少 model 和 default_system_prompt
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(partial_config))):
            config = Config()

            assert config.openrouter_api_key == FILE_API_KEY
            assert config.model == DEFAULT_MODEL  # 使用默认值
            assert config.default_system_prompt == DEFAULT_SYSTEM_PROMPT  # 使用默认值


class TestConfigEnvVar:
    """环境变量测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_config()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_config()

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    @patch.dict(os.environ, {'OPENROUTER_API_KEY': ENV_API_KEY})
    def test_env_var_api_key_when_file_empty(self, mock_exists):
        """测试：文件为空时使用环境变量"""
        # 文件中 API Key 为空字符串
        empty_file_config = {
            "openrouter_api_key": "",
            "model": DEFAULT_MODEL
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(empty_file_config))):
            config = Config()

            # 应该使用环境变量
            assert config.openrouter_api_key == ENV_API_KEY

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_file_api_key_used_when_set(self, mock_exists):
        """测试：文件中有 API Key 时使用文件中的值（不为空时）"""
        # 文件中有非空的 API Key
        file_config = {
            "openrouter_api_key": FILE_API_KEY,
            "model": DEFAULT_MODEL
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(file_config))):
            with patch.dict(os.environ, {'OPENROUTER_API_KEY': ENV_API_KEY}):
                config = Config()

                # 文件中的值应该被使用（因为不是空字符串）
                assert config.openrouter_api_key == FILE_API_KEY

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_env_var_not_set(self, mock_exists):
        """测试：环境变量未设置时使用文件中的值"""
        # 确保环境变量未设置
        env_key = os.environ.get('OPENROUTER_API_KEY')
        if env_key:
            # 如果有设置，临时移除
            del os.environ['OPENROUTER_API_KEY']

        file_config = {
            "openrouter_api_key": FILE_API_KEY,
            "model": DEFAULT_MODEL
        }

        try:
            with patch('builtins.open', mock_open(read_data=json.dumps(file_config))):
                config = Config()

                # 应该使用文件中的值
                assert config.openrouter_api_key == FILE_API_KEY
        finally:
            # 恢复环境变量
            if env_key:
                os.environ['OPENROUTER_API_KEY'] = env_key

    @patch.dict(os.environ, {}, clear=False)
    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_env_var_when_file_missing(self, mock_exists):
        """测试：文件不存在时使用环境变量"""
        # 设置环境变量
        os.environ['OPENROUTER_API_KEY'] = ENV_API_KEY

        config = Config()

        # 应该使用环境变量
        assert config.openrouter_api_key == ENV_API_KEY


class TestConfigMethods:
    """配置方法测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_config()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_config()

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_reload_method(self, mock_exists):
        """测试：验证 reload() 重新加载配置"""
        config = Config()

        # 初始配置应该是默认值
        assert config.model == DEFAULT_MODEL

        # Mock 文件存在且包含不同的配置
        new_config_data = {
            "openrouter_api_key": FILE_API_KEY,
            "model": "new-model"
        }

        # 同时 Mock exists 和 open
        with patch('src.voice_chat.core.config.Path.exists', return_value=True):
            with patch('builtins.open', mock_open(read_data=json.dumps(new_config_data))):
                config.reload()

                # 配置应该更新
                assert config.model == "new-model"

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_reload_with_invalid_json(self, mock_exists):
        """测试：reload 遇到无效 JSON 时回退到默认配置"""
        # 先加载有效配置
        valid_config = {
            "openrouter_api_key": FILE_API_KEY,
            "model": "initial-model"
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(valid_config))):
            config = Config()
            assert config.model == "initial-model"

        # 然后 reload 返回无效 JSON
        invalid_json = "{invalid"

        with patch('builtins.open', mock_open(read_data=invalid_json)):
            config.reload()

            # 应该回退到默认配置
            assert config.model == DEFAULT_MODEL

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_get_method_with_valid_key(self, mock_exists):
        """测试：验证 get() 方法获取有效键"""
        config = Config()

        assert config.get("model") == DEFAULT_MODEL
        assert config.get("openrouter_api_key") == DEFAULT_API_KEY

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_get_method_with_invalid_key(self, mock_exists):
        """测试：验证 get() 方法获取无效键返回默认值"""
        config = Config()

        # 无效键返回 None 或指定的默认值
        assert config.get("invalid_key") is None
        assert config.get("invalid_key", "default") == "default"

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_get_method_with_custom_default(self, mock_exists):
        """测试：get() 方法使用自定义默认值"""
        config_data = {
            "openrouter_api_key": FILE_API_KEY
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(config_data))):
            config = Config()

            # 获取存在的键
            assert config.get("openrouter_api_key") == FILE_API_KEY

            # 获取不存在的键，使用默认值
            assert config.get("non_existent_key", "my_default") == "my_default"
            assert config.get("non_existent_key") is None


class TestConfigSingleton:
    """单例模式测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_config()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_config()

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_get_config_returns_same_instance(self, mock_exists):
        """测试：验证单例模式"""
        config1 = get_config()
        config2 = get_config()

        # 应该返回同一个实例
        assert config1 is config2

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_reset_config_creates_new_instance(self, mock_exists):
        """测试：验证 reset 后创建新实例"""
        config1 = get_config()

        # 修改配置
        config1._config["custom_field"] = "custom_value"

        # 重置
        reset_config()
        config2 = get_config()

        # 应该是新实例
        assert config1 is not config2

        # 新实例不应该有之前的修改
        assert config2.get("custom_field") is None

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_singleton_persists_across_calls(self, mock_exists):
        """测试：单例在多次调用间保持一致"""
        configs = [get_config() for _ in range(5)]

        # 所有引用应该指向同一个对象
        assert all(c is configs[0] for c in configs)

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_multiple_resets(self, mock_exists):
        """测试：多次重置单例"""
        config1 = get_config()
        reset_config()

        config2 = get_config()
        reset_config()

        config3 = get_config()

        # 每次重置后应该创建新实例
        assert config1 is not config2
        assert config2 is not config3
        assert config1 is not config3


class TestConfigCustomPath:
    """自定义配置路径测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_config()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_config()

    def test_config_with_custom_path(self):
        """测试：使用自定义配置路径"""
        custom_config = {
            "openrouter_api_key": "custom_key",
            "model": "custom_model"
        }

        # 创建一个临时的自定义路径
        custom_path = "/tmp/custom_config.json"

        with patch('src.voice_chat.core.config.Path.exists', return_value=True):
            with patch('builtins.open', mock_open(read_data=json.dumps(custom_config))):
                config = Config(config_path=custom_path)

                assert config.openrouter_api_key == "custom_key"
                assert config.model == "custom_model"


class TestConfigEdgeCases:
    """边界条件测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_config()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_config()

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_empty_json_object(self, mock_exists):
        """测试：空的 JSON 对象"""
        with patch('builtins.open', mock_open(read_data=json.dumps({}))):
            config = Config()

            # 应该使用默认值
            assert config.openrouter_api_key == DEFAULT_API_KEY
            assert config.model == DEFAULT_MODEL

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_null_values_in_config(self, mock_exists):
        """测试：配置中包含 null 值"""
        config_with_nulls = {
            "openrouter_api_key": None,
            "model": None
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(config_with_nulls))):
            config = Config()

            # get 方法应该返回 None，但属性应该有默认值
            assert config.get("openrouter_api_key") is None
            # 属性使用 get 的默认值参数
            assert config.openrouter_api_key == ""  # 空字符串是默认值

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_config_with_extra_fields(self, mock_exists):
        """测试：配置中包含额外字段"""
        config_with_extra = {
            "openrouter_api_key": FILE_API_KEY,
            "model": DEFAULT_MODEL,
            "extra_field_1": "value1",
            "extra_field_2": "value2"
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(config_with_extra))):
            config = Config()

            # 应该能够获取额外字段
            assert config.get("extra_field_1") == "value1"
            assert config.get("extra_field_2") == "value2"

    @patch('src.voice_chat.core.config.Path.exists', return_value=True)
    def test_config_update_via_reload(self, mock_exists):
        """测试：通过 reload 更新配置"""
        # 初始配置
        initial_config = {
            "openrouter_api_key": "initial_key",
            "model": "initial_model"
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(initial_config))):
            config = Config()
            assert config.openrouter_api_key == "initial_key"

        # 更新后的配置
        updated_config = {
            "openrouter_api_key": "updated_key",
            "model": "updated_model"
        }

        with patch('builtins.open', mock_open(read_data=json.dumps(updated_config))):
            config.reload()
            assert config.openrouter_api_key == "updated_key"
            assert config.model == "updated_model"


class TestConfigPropertyDefaults:
    """配置属性默认值测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        reset_config()

    def teardown_method(self):
        """每个测试方法后的清理"""
        reset_config()

    @patch('src.voice_chat.core.config.Path.exists', return_value=False)
    def test_property_defaults_without_config(self, mock_exists):
        """测试：没有配置文件时属性的默认值"""
        config = Config()

        # 验证所有属性的默认值
        assert config.openrouter_api_key == ""
        assert config.model == "openai/gpt-audio-mini"
        assert config.default_system_prompt == DEFAULT_SYSTEM_PROMPT
        assert config.openrouter_base_url == DEFAULT_BASE_URL


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
