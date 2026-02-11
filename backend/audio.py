"""
音频处理模块
处理音频格式转换 (webm -> wav) 和 base64 编解码
"""

import base64
import io
import os
import tempfile
from typing import Optional, Tuple

# 自定义异常类
class PCM16ConversionError(Exception):
    """PCM16 转 WAV 失败异常"""
    pass

try:
    from pydub import AudioSegment
    from pydub.utils import which
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False


class AudioProcessor:
    """音频处理器"""

    SUPPORTED_INPUT_FORMATS = ["webm", "wav", "mp3", "ogg"]
    OUTPUT_FORMAT = "wav"

    def __init__(self):
        """初始化音频处理器"""
        if not PYDUB_AVAILABLE:
            print("警告: pydub 未安装，音频转换功能将受限")
            return

        # 配置 ffmpeg 路径
        self._configure_ffmpeg()

    def _configure_ffmpeg(self):
        """配置 ffmpeg 路径"""
        # 常见的 ffmpeg 安装路径
        ffmpeg_paths = [
            r"C:\Users\MR\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin\ffmpeg.exe",
            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
            r"C:\ffmpeg\bin\ffmpeg.exe",
        ]

        # 先尝试使用 which 查找
        ffmpeg_exe = which("ffmpeg")

        # 如果找不到，尝试预设路径
        if not ffmpeg_exe:
            for path in ffmpeg_paths:
                if os.path.exists(path):
                    ffmpeg_exe = path
                    break

        if ffmpeg_exe:
            AudioSegment.converter = ffmpeg_exe
            print(f"使用 ffmpeg: {ffmpeg_exe}")
        else:
            print("警告: 未找到 ffmpeg，音频转换可能失败")

    def decode_base64(self, base64_data: str) -> bytes:
        """
        解码 base64 音频数据

        Args:
            base64_data: base64 编码的音频字符串

        Returns:
            解码后的字节数据
        """
        # 移除可能的数据 URI 前缀
        if "," in base64_data:
            base64_data = base64_data.split(",", 1)[1]

        return base64.b64decode(base64_data)

    def encode_base64(self, data: bytes) -> str:
        """
        将字节数据编码为 base64

        Args:
            data: 字节数据

        Returns:
            base64 编码的字符串
        """
        return base64.b64encode(data).decode("utf-8")

    def convert_to_wav(
        self,
        audio_data: bytes,
        input_format: str
    ) -> Optional[bytes]:
        """
        将音频转换为 WAV 格式

        Args:
            audio_data: 输入音频字节数据
            input_format: 输入格式 (webm, wav, mp3 等)

        Returns:
            WAV 格式的字节数据，转换失败返回 None
        """
        if not PYDUB_AVAILABLE:
            print("错误: pydub 未安装，无法进行音频转换")
            return None

        try:
            # 移除格式前后的点和空格
            input_format = input_format.lower().strip(". ").strip()

            if input_format == "wav":
                # 已经是 WAV 格式，直接返回
                return audio_data

            # 使用 pydub 进行转换
            audio = AudioSegment.from_file(
                io.BytesIO(audio_data),
                format=input_format
            )

            # 导出为 WAV
            wav_data = io.BytesIO()
            audio.export(wav_data, format="wav")
            return wav_data.getvalue()

        except Exception as e:
            print(f"音频转换失败: {e}")
            return None

    def process_input_audio(
        self,
        base64_audio: str,
        input_format: str = "webm"
    ) -> Optional[str]:
        """
        处理输入音频：解码并转换为 WAV 格式

        Args:
            base64_audio: base64 编码的音频
            input_format: 输入格式

        Returns:
            WAV 格式的 base64 编码字符串，失败返回 None
        """
        try:
            # 解码 base64
            audio_data = self.decode_base64(base64_audio)

            # 转换为 WAV
            wav_data = self.convert_to_wav(audio_data, input_format)

            if wav_data is None:
                return None

            # 重新编码为 base64
            return self.encode_base64(wav_data)

        except Exception as e:
            print(f"处理输入音频失败: {e}")
            return None

    def process_output_audio(self, wav_bytes: bytes) -> str:
        """
        处理输出音频：编码为 base64

        Args:
            wav_bytes: WAV 格式的字节数据

        Returns:
            base64 编码的字符串
        """
        return self.encode_base64(wav_bytes)

    def validate_audio_data(self, base64_audio: str) -> bool:
        """
        验证音频数据是否有效

        Args:
            base64_audio: base64 编码的音频

        Returns:
            是否有效
        """
        if not base64_audio or len(base64_audio) < 10:
            return False

        try:
            self.decode_base64(base64_audio)
            return True
        except Exception:
            return False

    def pcm16_to_wav(self, pcm16_base64: str) -> str:
        """
        将 base64 编码的 PCM16 音频数据转换为 base64 编码的 WAV 格式

        PCM16 格式说明（OpenAI gpt-audio-mini 输出格式）:
        - 采样率: 24000 Hz
        - 声道: 单声道 (1 channel)
        - 位深: 16bit PCM
        - 字节序: Little-endian

        Args:
            pcm16_base64: base64 编码的 PCM16 原始音频数据

        Returns:
            base64 编码的 WAV 音频数据

        Raises:
            PCM16ConversionError: 当 PCM16 转 WAV 失败时
        """
        # 验证输入
        if not pcm16_base64 or len(pcm16_base64) == 0:
            raise PCM16ConversionError("PCM16 数据为空")

        try:
            # 解码 base64 PCM16 数据
            pcm_data = self.decode_base64(pcm16_base64)
        except Exception as e:
            raise PCM16ConversionError(f"Base64 解码失败: {e}") from e

        if not PYDUB_AVAILABLE:
            raise PCM16ConversionError("pydub 未安装，无法进行 PCM16 转 WAV")

        try:
            # 使用 pydub 从原始 PCM16 数据创建音频段
            # 参数说明：
            # - sample_width=2: 16bit = 2 字节
            # - frame_rate=24000: OpenAI gpt-audio-mini 标准采样率
            # - channels=1: 单声道
            audio = AudioSegment(
                data=pcm_data,
                sample_width=2,
                frame_rate=24000,
                channels=1
            )

            # 导出为 WAV 格式
            wav_buffer = io.BytesIO()
            audio.export(wav_buffer, format="wav")
            wav_data = wav_buffer.getvalue()

            # 编码为 base64
            return self.encode_base64(wav_data)

        except Exception as e:
            error_msg = f"PCM16 转 WAV 失败: {e}"
            print(error_msg)
            raise PCM16ConversionError(error_msg) from e


# 全局音频处理器实例
_audio_processor: Optional[AudioProcessor] = None


def get_audio_processor() -> AudioProcessor:
    """
    获取全局音频处理器实例（单例模式）

    Returns:
        AudioProcessor 实例
    """
    global _audio_processor
    if _audio_processor is None:
        _audio_processor = AudioProcessor()
    return _audio_processor


def reset_audio_processor() -> None:
    """
    重置全局音频处理器实例

    用于配置更改或代码更新后强制重新初始化
    """
    global _audio_processor
    _audio_processor = None


# 导出异常类，供其他模块使用
__all__ = [
    "AudioProcessor",
    "get_audio_processor",
    "reset_audio_processor",
    "PCM16ConversionError",
]
