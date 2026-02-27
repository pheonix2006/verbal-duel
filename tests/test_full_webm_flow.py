"""
测试完整的 WebM 音频处理流程
模拟主页面的完整请求链路
"""

import base64
import json
from src.voice_chat.services.audio import get_audio_processor
from src.voice_chat.services.chat import get_chat_manager
from src.voice_chat.core.config import get_config


def create_test_wav_header() -> bytes:
    """创建一个有效的 WAV 文件头（无数据）"""
    wav_header = bytearray(44)

    # RIFF chunk
    wav_header[0:4] = b'RIFF'
    wav_header[4:8] = (36).to_bytes(4, 'little')
    wav_header[8:12] = b'WAVE'

    # fmt subchunk
    wav_header[12:16] = b'fmt '
    wav_header[16:20] = (16).to_bytes(4, 'little')
    wav_header[20:22] = (1).to_bytes(2, 'little')  # PCM
    wav_header[22:24] = (1).to_bytes(2, 'little')  # Mono
    wav_header[24:28] = (24000).to_bytes(4, 'little')  # 24kHz
    wav_header[28:32] = (48000).to_bytes(4, 'little')  # ByteRate
    wav_header[32:34] = (2).to_bytes(2, 'little')  # BlockAlign
    wav_header[34:36] = (16).to_bytes(2, 'little')  # BitsPerSample

    # data subchunk
    wav_header[36:40] = b'data'
    wav_header[40:44] = (0).to_bytes(4, 'little')

    return bytes(wav_header)


def test_wav_to_api_flow():
    """测试 WAV 输入的流程（类似 debug-audio.html）"""
    print("=" * 60)
    print("测试 WAV 输入流程（debug-audio.html 场景）")
    print("=" * 60)

    config = get_config()
    audio_processor = get_audio_processor()
    chat_manager = get_chat_manager()

    # 创建测试 WAV 数据
    wav_bytes = create_test_wav_header()
    wav_base64 = base64.b64encode(wav_bytes).decode('utf-8')

    print(f"1. 输入 WAV base64 长度: {len(wav_base64)}")
    print(f"2. WAV base64 前缀: {wav_base64[:10]}")
    print(f"3. 配置 convert_audio_backend: {config.convert_audio_backend}")

    # 验证输入
    is_valid = audio_processor.validate_audio_data(wav_base64)
    print(f"4. 输入验证结果: {is_valid}")

    if not is_valid:
        print("❌ 输入验证失败！")
        return

    # 调用 chat
    print(f"5. 调用 chat API...")
    response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(wav_base64)

    if error:
        print(f"❌ Chat 错误: {error}")
        return

    print(f"6. 响应音频长度: {len(response_audio) if response_audio else 0}")
    print(f"7. 响应文本: {response_text}")

    if response_audio:
        # 检查返回的音频格式
        audio_prefix = response_audio[:5]
        print(f"8. 响应音频前缀: {audio_prefix}")

        if audio_prefix == "UklGR":
            print("✅ 响应是 WAV 格式（RIFF = UklGR in base64）")

            # 进一步验证
            decoded = base64.b64decode(response_audio)
            if decoded[:4] == b'RIFF' and decoded[8:12] == b'WAVE':
                print("✅ WAV 头验证通过")
            else:
                print(f"⚠️  WAV 头异常: {decoded[:12]}")
        else:
            print(f"⚠️  响应不是 WAV 格式，前缀: {audio_prefix}")
    else:
        print("⚠️  没有响应音频")


def test_pcm16_response_handling():
    """测试当后端返回 PCM16 时的处理"""
    print("\n" + "=" * 60)
    print("测试 PCM16 响应处理")
    print("=" * 60)

    audio_processor = get_audio_processor()

    # 创建测试 PCM16 数据
    pcm16_data = b'\x00\x00' * 100
    pcm16_base64 = base64.b64encode(pcm16_data).decode('utf-8')

    print(f"1. PCM16 base64 前缀: {pcm16_base64[:10]}")
    print(f"2. PCM16 是否像 WAV: {pcm16_base64[:5] == 'UklGR'}")

    # 转换为 WAV
    wav_result = audio_processor.pcm16_to_wav(pcm16_base64)

    print(f"3. 转换后 WAV 前缀: {wav_result[:10]}")
    print(f"4. 转换后 WAV 是否有效: {wav_result[:5] == 'UklGR'}")


def simulate_webm_input():
    """模拟 WebM 输入（主页面场景）"""
    print("\n" + "=" * 60)
    print("模拟 WebM 输入流程（主页面场景）")
    print("=" * 60)

    audio_processor = get_audio_processor()

    # 注意：真实的 WebM 文件需要完整的文件结构
    # 这里我们模拟一个 "转换失败但 somehow 数据继续传递" 的情况

    # 假设 WebM 转换产生了某种数据，但不是标准 WAV
    # 创建一个假的数据，模拟转换问题
    fake_converted_data = "NOT_REAL_WAV_DATA_HERE"

    print(f"1. 模拟的转换结果前缀: {fake_converted_data[:20]}")
    print(f"2. 这会被识别为 WAV 吗: {fake_converted_data[:5] == 'UklGR'}")


def check_response_audio_content():
    """检查 OpenAI API 实际返回的内容"""
    print("\n" + "=" * 60)
    print("检查可能的 API 响应内容")
    print("=" * 60)

    # 创建测试 PCM16 数据
    pcm16_data = b'\x00\x00' * 100
    pcm16_base64 = base64.b64encode(pcm16_data).decode('utf-8')

    # 检查各种可能的情况
    cases = [
        ("空字符串", ""),
        ("None 值", None),
        ("空白字符", "   "),
        ("无效 base64", "NOT_VALID_BASE64!!!"),
        ("有效的 PCM16", pcm16_base64),
    ]

    for name, value in cases:
        print(f"\n测试用例: {name}")
        print(f"  值: {repr(value)[:50]}")

        # 检查 truthiness
        print(f"  bool(value): {bool(value)}")

        # 检查前缀
        if value and len(value) >= 5:
            prefix = value[:5]
            print(f"  前缀: {prefix}")
            print(f"  是 WAV: {prefix == 'UklGR'}")


if __name__ == "__main__":
    check_response_audio_content()
    test_pcm16_response_handling()
    test_wav_to_api_flow()
    simulate_webm_input()

    print("\n" + "=" * 60)
    print("诊断完成")
    print("=" * 60)
