"""
测试 WAV base64 格式验证

验证后端返回的 WAV base64 数据格式是否符合前端验证要求
"""

import base64
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import io
from pydub import AudioSegment
from src.voice_chat.services.audio import AudioProcessor


class TestWAVBase64Format:
    """测试 WAV base64 格式"""

    def setup_method(self):
        """每个测试方法前的设置"""
        from src.voice_chat.services import audio
        audio._audio_processor = None
        self.processor = audio.get_audio_processor()

    def test_wav_header_base64_encoding(self):
        """测试：WAV 头部的 base64 编码格式"""
        # 创建 WAV 文件头
        wav_header = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"

        # 编码为 base64
        wav_base64 = base64.b64encode(wav_header).decode("utf-8")

        print(f"\nWAV 头部 base64: {wav_base64}")
        print(f"前 5 个字符: {wav_base64[:5]}")
        print(f"前 8 个字符: {wav_base64[:8]}")

        # 前端验证检查: "UklGR"
        assert wav_base64[:5] == "UklGR", f"WAV base64 前缀应该是 'UklGR'，实际是 '{wav_base64[:5]}'"

    def test_pcm16_to_wav_output_format(self):
        """测试：pcm16_to_wav 输出的格式是否符合前端验证"""
        # 创建 PCM16 数据
        audio = AudioSegment.silent(duration=100, frame_rate=24000)
        audio = audio.set_channels(1)
        audio = audio.set_sample_width(2)

        # 导出为 PCM16
        pcm16_buffer = io.BytesIO()
        audio.export(pcm16_buffer, format="s16le", codec="pcm_s16le")
        pcm16_base64 = base64.b64encode(pcm16_buffer.getvalue()).decode("utf-8")

        # 转换为 WAV
        wav_base64 = self.processor.pcm16_to_wav(pcm16_base64)

        print(f"\nPCM16 转 WAV 后的 base64:")
        print(f"  - 总长度: {len(wav_base64)}")
        print(f"  - 前 5 个字符: {wav_base64[:5]}")
        print(f"  - 前 8 个字符: {wav_base64[:8]}")
        print(f"  - 前 20 个字符: {wav_base64[:20]}")

        # 验证前缀
        assert wav_base64[:5] == "UklGR", f"WAV base64 前缀应该是 'UklGR'，实际是 '{wav_base64[:5]}'"

        # 解码验证
        wav_bytes = base64.b64decode(wav_base64)
        assert wav_bytes[:4] == b"RIFF", "解码后应该以 RIFF 开头"
        assert wav_bytes[8:12] == b"WAVE", "应该有 WAVE 标识"

    def test_full_wav_base64_structure(self):
        """测试：完整的 WAV base64 结构"""
        # 创建完整的 WAV 数据
        audio = AudioSegment.silent(duration=500, frame_rate=24000)
        audio = audio.set_channels(1)
        audio = audio.set_sample_width(2)

        # 导出为 WAV（不是 PCM16）
        wav_buffer = io.BytesIO()
        audio.export(wav_buffer, format="wav")
        wav_bytes = wav_buffer.getvalue()
        wav_base64 = base64.b64encode(wav_bytes).decode("utf-8")

        print(f"\n完整 WAV base64:")
        print(f"  - 总长度: {len(wav_base64)}")
        print(f"  - 前 5 个字符: {wav_base64[:5]}")
        print(f"  - 前 8 个字符: {wav_base64[:8]}")
        print(f"  - 字节 0-3 (RIFF): {wav_bytes[:4]}")
        print(f"  - 字节 8-11 (WAVE): {wav_bytes[8:12]}")

        # 前端验证: 检查前 5 个字符
        riff_prefix = wav_base64[:5]
        assert riff_prefix == "UklGR", f"前缀应该是 'UklGR'，实际是 '{riff_prefix}'"

        # 进一步验证：解码后检查
        decoded = base64.b64decode(wav_base64)
        assert decoded[:4] == b"RIFF"
        assert decoded[8:12] == b"WAVE"


def test_real_api_data_format():
    """测试真实 API 数据的 base64 格式"""
    import json
    from pathlib import Path
    from openai import OpenAI

    # 加载配置
    config_path = Path(__file__).parent.parent / "config.json"
    if not config_path.exists():
        pytest.skip("配置文件不存在")

    with open(config_path, "r") as f:
        config = json.load(f)

    api_key = config.get("openrouter_api_key")
    if not api_key:
        pytest.skip("API Key 未配置")

    # 发送请求
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )

    stream = client.chat.completions.create(
        model="openai/gpt-audio-mini",
        modalities=["text", "audio"],
        audio={"voice": "alloy", "format": "pcm16"},
        messages=[
            {"role": "user", "content": "Say hello briefly"}
        ],
        stream=True,
    )

    # 收集音频数据
    audio_data_chunks = []
    for chunk in stream:
        if len(chunk.choices) > 0:
            delta = chunk.choices[0].delta
            if hasattr(delta, 'audio') and delta.audio:
                audio = delta.audio
                if isinstance(audio, dict) and 'data' in audio:
                    audio_data_chunks.append(audio['data'])

    if not audio_data_chunks:
        pytest.skip("未获取到音频数据")

    # 合并所有 chunk
    combined_pcm16 = ''.join(audio_data_chunks)

    print(f"\n真实 API PCM16 数据:")
    print(f"  - 总长度: {len(combined_pcm16)}")
    print(f"  - 前 5 个字符: {combined_pcm16[:5]}")
    print(f"  - 前 8 个字符: {combined_pcm16[:8]}")

    # 转换为 WAV
    from backend import audio
    audio._audio_processor = None
    processor = audio.get_audio_processor()

    wav_base64 = processor.pcm16_to_wav(combined_pcm16)

    print(f"\n转换后的 WAV base64:")
    print(f"  - 总长度: {len(wav_base64)}")
    print(f"  - 前 5 个字符: {wav_base64[:5]}")
    print(f"  - 前 8 个字符: {wav_base64[:8]}")
    print(f"  - 前 20 个字符: {wav_base64[:20]}")

    # 验证前端验证要求
    riff_prefix = wav_base64[:5]
    assert riff_prefix == "UklGR", f"前端验证需要前缀 'UklGR'，实际是 '{riff_prefix}'"

    # 解码验证
    wav_bytes = base64.b64decode(wav_base64)
    assert wav_bytes[:4] == b"RIFF"
    assert wav_bytes[8:12] == b"WAVE"

    print("\n✓ 格式验证通过，符合前端要求")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
