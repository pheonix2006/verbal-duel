"""
测试真实 OpenRouter API 返回的音频数据编码格式

根据诊断脚本的输出，API 返回的 audio['data'] 不是标准的 base64 格式。
这个测试文件用于验证实际的数据格式，并找出正确的解码方式。
"""

import base64
import io
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from pydub import AudioSegment
from src.voice_chat.services.audio import AudioProcessor, PCM16ConversionError


# 从诊断脚本获取的真实 API 返回数据样本
# 这是从实际 API 响应中提取的 audio['data'] 的前几个字符
REAL_API_AUDIO_DATA_SAMPLE = "9f/0//X/9P/0//T/9P/z//P/9P/y//P/8//y//L/8v/x//L/8P/x//H/8P/x//H/7//x//D/7//w//D/7//w/+//7//v/+7/8P/v"


class TestRealAPIAudioEncoding:
    """测试真实 API 音频数据编码"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # 重置单例
        from src.voice_chat.services import audio
        audio._audio_processor = None
        self.processor = audio.get_audio_processor()

    def test_real_api_data_is_not_standard_base64(self):
        """测试：真实 API 数据不是标准 base64"""
        # 标准_base64 字符集: A-Za-z0-9+/=
        standard_base64_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=")

        # 检查样本数据
        non_base64_chars = [c for c in REAL_API_AUDIO_DATA_SAMPLE if c not in standard_base64_chars]

        print(f"\n真实 API 数据样本: {REAL_API_AUDIO_DATA_SAMPLE[:50]}...")
        print(f"非 base64 字符: {set(non_base64_chars)}")

        # 数据中包含 '/' 字符，但在 base64 中 '/' 是合法的
        # 但数据模式看起来不像 base64
        # 让我们检查是否是 URL-safe base64
        url_safe_base64_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_=")
        non_urlsafe_chars = [c for c in REAL_API_AUDIO_DATA_SAMPLE if c not in url_safe_base64_chars]

        print(f"非 URL-safe base64 字符: {set(non_urlsafe_chars)}")

        # 实际上，数据看起来像是某种转义或编码后的格式
        # 让我们尝试不同的解码方式

    def test_try_base64_decode_on_real_data(self):
        """测试：尝试对真实 API 数据进行 base64 解码"""
        # 注意：这个数据可能不完整，所以解码可能失败
        # 但我们可以测试解码行为

        try:
            # 尝试标准 base64 解码
            decoded = base64.b64decode(REAL_API_AUDIO_DATA_SAMPLE)
            print(f"\n标准 base64 解码成功，得到 {len(decoded)} 字节")
        except Exception as e:
            print(f"\n标准 base64 解码失败: {e}")

        # 尝试 URL-safe base64
        try:
            # URL-safe base64 用 - 和 _ 代替 + 和 /
            # 但我们的数据包含 /，所以可能需要转换
            url_safe_data = REAL_API_AUDIO_DATA_SAMPLE.replace('-', '+').replace('_', '/')
            decoded = base64.b64decode(url_safe_data)
            print(f"URL-safe base64 解码成功，得到 {len(decoded)} 字节")
        except Exception as e:
            print(f"URL-safe base64 解码失败: {e}")

    def test_check_data_pattern(self):
        """测试：分析数据模式"""
        # 样本数据: 9f/0//X/9P/0//T/9P/z//P/9P/y//P/8//y//L/8v/x//L/8P/x//H/8P/x//H/7//x//D/7//w//D/7//w/+//7//v/+7/8P/v

        # 观察模式：似乎有重复的 // 字符
        # 这可能是某种转义格式

        print(f"\n数据模式分析:")
        print(f"  - 总字符数: {len(REAL_API_AUDIO_DATA_SAMPLE)}")
        print(f"  - // 出现次数: {REAL_API_AUDIO_DATA_SAMPLE.count('//')}")
        print(f"  - / 出现次数: {REAL_API_AUDIO_DATA_SAMPLE.count('/')}")

        # 可能的编码方式：
        # 1. 这是某种特殊的 base64 变体
        # 2. 这是 base64 经过 URL 编码或其他转义
        # 3. 这是完全不同的编码格式

    def test_url_decoding(self):
        """测试：尝试 URL 解码"""
        from urllib.parse import unquote

        # 尝试 URL 解码
        try:
            url_decoded = unquote(REAL_API_AUDIO_DATA_SAMPLE)
            print(f"\nURL 解码后: {url_decoded[:50]}...")

            # 然后尝试 base64 解码
            decoded = base64.b64decode(url_decoded)
            print(f"URL 解码后 base64 解码成功，得到 {len(decoded)} 字节")
        except Exception as e:
            print(f"URL 解码失败: {e}")


class TestPCM16DataFromAPI:
    """测试从 API 获取的 PCM16 数据"""

    def setup_method(self):
        """每个测试方法前的设置"""
        from src.voice_chat.services import audio
        audio._audio_processor = None
        self.processor = audio.get_audio_processor()

    def test_create_simulated_api_data_like_real(self):
        """测试：创建类似真实 API 格式的模拟数据"""

        # 首先创建标准的 PCM16 数据
        audio = AudioSegment.silent(duration=100, frame_rate=24000)
        audio = audio.set_channels(1)
        audio = audio.set_sample_width(2)

        # 导出为 PCM16
        pcm16_buffer = io.BytesIO()
        audio.export(pcm16_buffer, format="s16le", codec="pcm_s16le")
        pcm16_bytes = pcm16_buffer.getvalue()

        # 标准 base64 编码
        standard_base64 = base64.b64encode(pcm16_bytes).decode("utf-8")

        print(f"\n标准 base64 编码:")
        print(f"  - 前 50 字符: {standard_base64[:50]}")
        print(f"  - 总长度: {len(standard_base64)}")

        # 真实 API 数据的前 50 字符
        real_api_sample = REAL_API_AUDIO_DATA_SAMPLE[:50]
        print(f"\n真实 API 数据:")
        print(f"  - 前 50 字符: {real_api_sample}")

        # 对比
        print(f"\n格式对比:")
        print(f"  - 标准 base64: 字母和数字为主，偶尔 + / =")
        print(f"  - 真实 API: 大量 // 重复")

    def test_what_if_api_returns_modified_base64(self):
        """测试：假设 API 返回的是修改过的 base64"""

        # 假设：API 可能在 base64 数据中插入了额外字符
        # 或者使用了某种转义格式

        # 让我们尝试反转可能的转换
        sample = REAL_API_AUDIO_DATA_SAMPLE

        # 可能性 1: // 是转义序列
        # 可能性 2: 数据被分割并重新格式化
        # 可能性 3: 这完全不是 base64，而是其他编码

        print(f"\n尝试不同的解码方式:")

        # 尝试：移除重复的 /
        cleaned = sample.replace('//', '')
        print(f"  - 移除 // 后: {cleaned[:50]}")
        try:
            decoded = base64.b64decode(cleaned)
            print(f"    解码成功: {len(decoded)} 字节")
        except:
            print(f"    解码失败")

        # 尝试：将 // 视为单个 /
        normalized = sample.replace('//', '/')
        print(f"  - // 替换为 / 后: {normalized[:50]}")
        try:
            decoded = base64.b64decode(normalized)
            print(f"    解码成功: {len(decoded)} 字节")
        except:
            print(f"    解码失败")


def fetch_real_api_audio_data():
    """
    辅助函数：获取真实的 API 音频数据
    用于测试，从实际 API 调用中获取音频数据
    """
    import json
    from pathlib import Path
    from openai import OpenAI

    # 加载配置
    config_path = Path(__file__).parent.parent / "config.json"
    if not config_path.exists():
        return None

    with open(config_path, "r") as f:
        config = json.load(f)

    api_key = config.get("openrouter_api_key")
    if not api_key:
        return None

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

    if audio_data_chunks:
        # 合并所有 chunk
        combined_audio_data = ''.join(audio_data_chunks)
        return combined_audio_data

    return None


class TestWithRealAPIData:
    """使用真实 API 数据进行测试"""

    def test_fetch_and_analyze_real_audio_data(self):
        """测试：获取并分析真实的音频数据"""
        real_data = fetch_real_api_audio_data()

        if real_data is None:
            pytest.skip("无法获取真实 API 数据（可能缺少 API Key）")

        print(f"\n真实 API 音频数据:")
        print(f"  - 总长度: {len(real_data)} 字符")
        print(f"  - 前 100 字符: {real_data[:100]}")
        print(f"  - 后 100 字符: {real_data[-100:]}")

        # 分析数据格式
        # 检查是否包含非 base64 字符
        base64_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=")
        non_base64_chars = set(real_data) - base64_chars

        print(f"  - 非 base64 字符: {non_base64_chars}")

        # 尝试直接解码
        try:
            decoded = base64.b64decode(real_data)
            print(f"  - 直接 base64 解码成功: {len(decoded)} 字节")

            # 验证解码后的数据
            # 检查是否是有效的 PCM16 数据
            if len(decoded) % 2 == 0:
                print(f"  - 数据长度是 2 的倍数，可能是 PCM16")
            else:
                print(f"  - 警告: 数据长度不是 2 的倍数")

        except Exception as e:
            print(f"  - 直接 base64 解码失败: {e}")

            # 尝试 URL 解码
            from urllib.parse import unquote
            try:
                url_decoded = unquote(real_data)
                decoded = base64.b64decode(url_decoded)
                print(f"  - URL 解码后 base64 成功: {len(decoded)} 字节")
            except Exception as e2:
                print(f"  - URL 解码也失败: {e2}")

    def test_convert_real_api_audio_with_processor(self):
        """测试：使用 AudioProcessor 转换真实 API 数据"""
        real_data = fetch_real_api_audio_data()

        if real_data is None:
            pytest.skip("无法获取真实 API 数据（可能缺少 API Key）")

        from src.voice_chat.services import audio
        audio._audio_processor = None
        processor = audio.get_audio_processor()

        # 尝试转换
        try:
            wav_base64 = processor.pcm16_to_wav(real_data)
            print(f"\n转换成功!")
            print(f"  - WAV base64 长度: {len(wav_base64)}")

            # 验证结果
            wav_bytes = base64.b64decode(wav_base64)
            print(f"  - WAV 字节长度: {len(wav_bytes)}")
            print(f"  - WAV 头: {wav_bytes[:4]}")

            assert wav_bytes[:4] == b"RIFF", "应该是有效的 WAV 格式"

        except PCM16ConversionError as e:
            print(f"\n转换失败: {e}")
            # 这是我们预期要修复的问题
            pytest.fail(f"真实 API 数据转换失败: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
