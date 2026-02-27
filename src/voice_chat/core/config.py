"""
配置管理模块
从 config.json 加载应用配置
"""

import json
import os
from pathlib import Path
from typing import Optional


class Config:
    """应用配置类"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置

        Args:
            config_path: 配置文件路径，默认为项目根目录下的 config.json
        """
        if config_path is None:
            # 获取项目根目录（从 src/voice_chat/core 向上 3 层）
            root_dir = Path(__file__).parent.parent.parent.parent
            config_path = root_dir / "config.json"

        self.config_path = Path(config_path)
        self._config = self._load_config()

    def _load_config(self) -> dict:
        """
        从 JSON 文件加载配置

        Returns:
            配置字典
        """
        if not self.config_path.exists():
            # 返回默认配置
            return self._get_default_config()

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"警告: 配置文件加载失败，使用默认配置。错误: {e}")
            return self._get_default_config()

    def _get_default_config(self) -> dict:
        """
        获取默认配置

        Returns:
            默认配置字典
        """
        return {
            "openrouter_api_key": "",
            "model": "openai/gpt-audio-mini",
            "default_system_prompt": "你是一个友好的英语对话伙伴，帮助用户练习英语口语。",
            "convert_audio_backend": True  # 是否在后端将 PCM16 转换为 WAV
        }

    def get(self, key: str, default=None):
        """
        获取配置项

        Args:
            key: 配置键
            default: 默认值

        Returns:
            配置值
        """
        return self._config.get(key, default)

    @property
    def openrouter_api_key(self) -> str:
        """获取 OpenRouter API Key"""
        key = self.get("openrouter_api_key", "")
        if not key:
            # 尝试从环境变量获取
            key = os.getenv("OPENROUTER_API_KEY", "")
        return key

    @property
    def model(self) -> str:
        """获取模型名称"""
        return self.get("model", "openai/gpt-audio-mini")

    @property
    def default_system_prompt(self) -> str:
        """获取默认系统提示词"""
        return self.get(
            "default_system_prompt",
            "你是一个友好的英语对话伙伴，帮助用户练习英语口语。"
        )

    @property
    def openrouter_base_url(self) -> str:
        """获取 OpenRouter API 基础 URL"""
        return self.get("openrouter_base_url", "https://openrouter.ai/api/v1")

    @property
    def convert_audio_backend(self) -> bool:
        """是否在后端将 PCM16 转换为 WAV"""
        return self.get("convert_audio_backend", True)

    @property
    def scenario_model(self) -> str:
        """获取场景生成专用模型"""
        return self.get("scenario_model", "openai/gpt-4o-mini")

    def reload(self) -> None:
        """重新加载配置文件"""
        self._config = self._load_config()


# 全局配置实例
_config: Optional[Config] = None


def get_config() -> Config:
    """
    获取全局配置实例（单例模式）

    Returns:
        Config 实例
    """
    global _config
    if _config is None:
        _config = Config()
    return _config


def reset_config() -> None:
    """重置全局配置实例"""
    global _config
    _config = None
