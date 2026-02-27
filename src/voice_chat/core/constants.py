"""常量定义"""

from pathlib import Path

# 项目根目录（从 src/voice_chat/core 向上 3 层）
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent

# 目录路径
STATIC_DIR = PROJECT_ROOT / "static"
DATA_DIR = PROJECT_ROOT / "data"

# 服务器配置
DEFAULT_PORT = 8002
DEFAULT_HOST = "0.0.0.0"

# 音频配置
SUPPORTED_AUDIO_FORMATS = ["webm", "wav", "mp3", "ogg"]
DEFAULT_AUDIO_FORMAT = "wav"

# 日志格式
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
