"""测试 core/config.py"""

import pytest


def test_config_import():
    """测试配置模块可以从新路径导入"""
    from src.voice_chat.core.config import get_config, reset_config, Config
    assert get_config is not None
    assert reset_config is not None
    assert Config is not None


def test_config_get_config():
    """测试获取配置"""
    from src.voice_chat.core.config import get_config
    config = get_config()
    assert config is not None
    assert hasattr(config, 'model')


def test_config_singleton():
    """测试配置单例"""
    from src.voice_chat.core.config import get_config, reset_config
    reset_config()
    config1 = get_config()
    config2 = get_config()
    assert config1 is config2
