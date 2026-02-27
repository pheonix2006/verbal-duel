"""
转录服务模块
提供音频转录为文字的功能

注意：由于 OpenRouter 不支持独立的 /audio/transcriptions 端点，
本服务使用 Chat Completions API 通过多模态模型进行转录。
"""

import logging
from typing import Optional

# 配置日志
logger = logging.getLogger(__name__)


class TranscriptionService:
    """音频转录服务，使用 Chat Completions API 将音频转换为文字"""

    # 支持的音频格式（OpenRouter Chat API 支持的格式）
    SUPPORTED_FORMATS = {
        "wav": "wav",
        "mp3": "mp3",
        "aiff": "aiff",
        "aac": "aac",
        "ogg": "ogg",
        "flac": "flac",
        "m4a": "m4a",
        "pcm16": "pcm16",
        "webm": "wav",  # webm 需要转换为 wav
    }

    def __init__(self, client, model: str = "google/gemini-2.5-flash-lite"):
        """
        初始化转录服务

        Args:
            client: OpenAI 客户端实例（连接到 OpenRouter）
            model: 用于转录的模型名称，默认为 gpt-4o-audio-preview（支持音频输入）
        """
        self.client = client
        self.model = model

    def transcribe(self, audio_base64: str, audio_format: str = "wav") -> Optional[str]:
        """
        转录音频为文字

        使用 Chat Completions API 发送音频，让多模态模型返回转录文字。

        Args:
            audio_base64: base64 编码的音频数据
            audio_format: 音频格式 (wav, mp3 等)，默认为 wav

        Returns:
            转录的文字，失败时返回 None
        """
        # 验证输入数据
        if not audio_base64:
            logger.warning("转录失败：音频数据为空")
            return None

        # 获取 API 支持的格式
        api_format = self.SUPPORTED_FORMATS.get(audio_format, audio_format)
        logger.info(f"开始转录，音频格式: {audio_format} -> API格式: {api_format}")

        try:
            # 使用 Chat Completions API 进行转录
            # 发送音频并要求模型转录
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "请将这段音频转录为文字。只输出转录的文字，不要添加任何解释或额外内容。如果音频是中文，输出中文；如果是英文，输出英文。",
                            },
                            {
                                "type": "input_audio",
                                "input_audio": {
                                    "data": audio_base64,
                                    "format": api_format,
                                },
                            },
                        ],
                    }
                ],
                max_tokens=1000,
            )

            # 检查响应是否有效
            if not response or not response.choices:
                logger.warning("转录返回空响应")
                return None

            # 提取转录文字
            content = response.choices[0].message.content
            if not content:
                logger.warning("转录返回空内容")
                return None

            # 清理并返回
            text = content.strip()
            if not text:
                logger.warning("转录返回空白文本")
                return None

            logger.info(f"转录成功: {text[:50]}...")
            return text

        except Exception as e:
            # 所有异常都优雅降级，返回 None
            logger.error(f"转录失败: {type(e).__name__}: {e}")
            return None
