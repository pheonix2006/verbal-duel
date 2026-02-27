"""
测试 WebM 到 WAV 的转换流程
验证转换后的数据是否符合 OpenAI API 要求
"""

import base64
import io
from src.voice_chat.services.audio import get_audio_processor
from src.voice_chat.core.config import get_config


def test_webm_conversion():
    """测试 WebM 转换为 WAV"""
    audio_processor = get_audio_processor()

    # 创建一个简单的测试 WebM 数据（前几个字节）
    # 真实的 WebM 文件头
    test_webm_header = bytes([
        0x1A, 0x45, 0xDF, 0xA3,  # EBML header
        0x01, 0x00, 0x00, 0x00,  # Version
        0x42, 0x86, 0x81, 0x01,  # DocType
        0x42, 0x82, 0x88, 0x77, 0x65, 0x62, 0x6D,  # DocType = "webm"
    ])

    test_webm_base64 = base64.b64encode(test_webm_header).decode('utf-8')

    print(f"测试 WebM 数据: {test_webm_base64[:50]}...")

    # 验证音频数据
    is_valid = audio_processor.validate_audio_data(test_webm_base64)
    print(f"音频数据验证结果: {is_valid}")

    # 转换为 WAV
    result = audio_processor.process_input_audio(test_webm_base64, 'webm')
    print(f"转换结果: {result}")

    if result:
        # 检查结果是否为有效的 WAV 格式
        decoded = base64.b64decode(result)
        header = decoded[:12]
        print(f"WAV 头: {header}")
        print(f"是否为 RIFF: {header[:4] == b'RIFF'}")
        print(f"是否为 WAVE: {header[8:12] == b'WAVE'}")


def test_wav_validation():
    """测试 WAV 格式验证"""
    audio_processor = get_audio_processor()

    # 创建一个简单的 WAV 文件头
    # 44 字节的 WAV 头 + 空数据
    wav_header = bytearray(44)

    # RIFF chunk
    wav_header[0:4] = b'RIFF'
    wav_header[4:8] = (36).to_bytes(4, 'little')  # file size - 8
    wav_header[8:12] = b'WAVE'

    # fmt subchunk
    wav_header[12:16] = b'fmt '
    wav_header[16:20] = (16).to_bytes(4, 'little')  # Subchunk1Size
    wav_header[20:22] = (1).to_bytes(2, 'little')  # AudioFormat (PCM)
    wav_header[22:24] = (1).to_bytes(2, 'little')  # NumChannels
    wav_header[24:28] = (24000).to_bytes(4, 'little')  # SampleRate
    wav_header[28:32] = (48000).to_bytes(4, 'little')  # ByteRate
    wav_header[32:34] = (2).to_bytes(2, 'little')  # BlockAlign
    wav_header[34:36] = (16).to_bytes(2, 'little')  # BitsPerSample

    # data subchunk
    wav_header[36:40] = b'data'
    wav_header[40:44] = (0).to_bytes(4, 'little')  # Subchunk2Size

    wav_base64 = base64.b64encode(bytes(wav_header)).decode('utf-8')
    print(f"WAV base64: {wav_base64[:50]}...")

    # 验证
    is_valid = audio_processor.validate_audio_data(wav_base64)
    print(f"WAV 验证结果: {is_valid}")

    # 检查 WAV 头标识
    decoded = base64.b64decode(wav_base64)
    print(f"RIFF 标识: {decoded[:4]}")
    print(f"WAVE 标识: {decoded[8:12]}")


def test_pcm16_to_wav():
    """测试 PCM16 转 WAV"""
    audio_processor = get_audio_processor()

    # 创建测试 PCM16 数据 (100 个采样点的静音)
    pcm16_data = bytes(200)  # 100 samples * 2 bytes
    pcm16_base64 = base64.b64encode(pcm16_data).decode('utf-8')

    print(f"测试 PCM16 数据: {pcm16_base64[:50]}...")

    try:
        wav_result = audio_processor.pcm16_to_wav(pcm16_base64)
        print(f"转换成功，结果长度: {len(wav_result)}")

        # 验证结果
        decoded = base64.b64decode(wav_result)
        print(f"RIFF 标识: {decoded[:4]}")
        print(f"WAVE 标识: {decoded[8:12]}")

        # 检查采样率等参数
        sample_rate = int.from_bytes(decoded[24:28], 'little')
        print(f"采样率: {sample_rate}")
    except Exception as e:
        print(f"转换失败: {e}")


def check_config():
    """检查配置"""
    config = get_config()
    print(f"convert_audio_backend: {config.convert_audio_backend}")
    print(f"model: {config.model}")


if __name__ == "__main__":
    print("=" * 50)
    print("1. 检查配置")
    print("=" * 50)
    check_config()

    print("\n" + "=" * 50)
    print("2. 测试 WAV 格式验证")
    print("=" * 50)
    test_wav_validation()

    print("\n" + "=" * 50)
    print("3. 测试 PCM16 转 WAV")
    print("=" * 50)
    test_pcm16_to_wav()

    print("\n" + "=" * 50)
    print("4. 测试 WebM 转 WAV")
    print("=" * 50)
    test_webm_conversion()
