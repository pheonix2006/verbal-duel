"""
测试真实 OpenRouter API 返回的音频数据格式
模拟实际 API 调用时 PCM16 音频数据的处理流程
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


def create_mock_api_audio_chunk(duration_ms: int = 100) -> dict:
    """
    模拟 OpenRouter API 返回的音频 chunk 格式

    根据 backend/chat.py:150-154 中的代码：
    - audio['data'] 是 base64 编码的 PCM16 音频数据
    - 多个 chunk 通过 ''.join() 连接

    Args:
        duration_ms: 音频持续时间（毫秒）

    Returns:
        模拟 API 返回的 audio dict 格式
    """
    # 创建测试音频（24000 Hz, 单声道, 16bit - OpenAI gpt-audio-mini 格式）
    audio = AudioSegment.silent(duration=duration_ms, frame_rate=24000)
    audio = audio.set_channels(1)  # 单声道
    audio = audio.set_sample_width(2)  # 16bit = 2 字节

    # 导出为 PCM16 原始数据（s16le = signed 16-bit little-endian）
    pcm16_buffer = io.BytesIO()
    audio.export(pcm16_buffer, format="s16le", codec="pcm_s16le")
    pcm16_bytes = pcm16_buffer.getvalue()

    # 编码为 base64（API 返回格式）
    pcm16_base64 = base64.b64encode(pcm16_bytes).decode("utf-8")

    # 返回模拟 API 格式的 audio dict
    return {
        'transcript': 'Hello',
        'data': pcm16_base64
    }


class TestRealAPIAudioFormat:
    """测试真实 API 音频数据格式的处理"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # 重置单例
        from src.voice_chat.services import audio
        audio._audio_processor = None
        self.processor = audio.get_audio_processor()

    def test_single_chunk_pcm16_conversion(self):
        """测试：单个 chunk 的 PCM16 转换"""
        # 创建单个音频 chunk
        audio_chunk = create_mock_api_audio_chunk(duration_ms=100)
        pcm16_base64 = audio_chunk['data']

        print(f"\n✓ 模拟 API 单个 chunk，PCM16 base64 长度: {len(pcm16_base64)}")

        # 转换为 WAV
        wav_base64 = self.processor.pcm16_to_wav(pcm16_base64)

        assert wav_base64 is not None, "转换结果不应为 None"

        # 验证是有效的 WAV
        wav_bytes = base64.b64decode(wav_base64)
        assert wav_bytes[:4] == b"RIFF", "结果应该是有效的 WAV 格式"
        print(f"✓ 单 chunk 转换成功，WAV 大小: {len(wav_bytes)} 字节")

    def test_multiple_chunks_joined(self):
        """测试：多个 chunk 通过 ''.join() 连接后的转换"""
        # 创建多个音频 chunk（模拟流式响应）
        chunk1 = create_mock_api_audio_chunk(duration_ms=50)
        chunk2 = create_mock_api_audio_chunk(duration_ms=50)
        chunk3 = create_mock_api_audio_chunk(duration_ms=50)

        # 这就是 chat.py 中第 154 行的做法
        response_audio_chunks = [chunk1['data'], chunk2['data'], chunk3['data']]
        response_audio = ''.join(response_audio_chunks)

        print(f"\n✓ 模拟 API 多个 chunk:")
        print(f"  - Chunk 1 长度: {len(chunk1['data'])}")
        print(f"  - Chunk 2 长度: {len(chunk2['data'])}")
        print(f"  - Chunk 3 长度: {len(chunk3['data'])}")
        print(f"  - Join 后总长度: {len(response_audio)}")

        # 验证连接后的长度
        expected_length = len(chunk1['data']) + len(chunk2['data']) + len(chunk3['data'])
        assert len(response_audio) == expected_length, "连接后长度应该等于各 chunk 长度之和"

        # 尝试转换连接后的 PCM16
        wav_base64 = self.processor.pcm16_to_wav(response_audio)

        assert wav_base64 is not None, "多 chunk 连接后的转换结果不应为 None"

        # 验证是有效的 WAV
        wav_bytes = base64.b64decode(wav_base64)
        assert wav_bytes[:4] == b"RIFF", "结果应该是有效的 WAV 格式"

        # 验证音频时长（应该是 150ms = 50+50+50）
        loaded_audio = AudioSegment.from_file(io.BytesIO(wav_bytes), format="wav")
        assert len(loaded_audio) == 150, f"音频时长应该是 150ms，实际是 {len(loaded_audio)}ms"

        print(f"✓ 多 chunk 连接转换成功，WAV 大小: {len(wav_bytes)} 字节，时长: {len(loaded_audio)}ms")

    def test_chunk_with_non_empty_audio(self):
        """测试：带实际音频内容的 chunk（不只是静音）"""
        # 创建一个有实际内容的音频（正弦波）
        import math
        import struct

        sample_rate = 24000
        duration_ms = 100
        num_samples = int(sample_rate * duration_ms / 1000)
        frequency = 440  # A4 音符

        pcm_data = bytearray()
        for i in range(num_samples):
            t = i / sample_rate
            # 生成正弦波，幅度为最大值的 50%
            sample = int(math.sin(2 * math.pi * frequency * t) * 16383)
            # 打包为 16-bit little-endian
            pcm_data.extend(struct.pack('<h', sample))

        # 编码为 base64（模拟 API 返回）
        pcm16_base64 = base64.b64encode(bytes(pcm_data)).decode("utf-8")

        print(f"\n✓ 模拟带内容的 API chunk，PCM16 数据大小: {len(pcm_data)} 字节")

        # 转换为 WAV
        wav_base64 = self.processor.pcm16_to_wav(pcm16_base64)

        assert wav_base64 is not None, "转换结果不应为 None"

        # 验证是有效的 WAV
        wav_bytes = base64.b64decode(wav_base64)
        assert wav_bytes[:4] == b"RIFF", "结果应该是有效的 WAV 格式"

        # 验证音频可以被加载
        loaded_audio = AudioSegment.from_file(io.BytesIO(wav_bytes), format="wav")
        assert len(loaded_audio) == duration_ms

        print(f"✓ 带内容 chunk 转换成功，WAV 大小: {len(wav_bytes)} 字节")

    def test_chunk_boundary_alignment(self):
        """测试：chunk 边界对齐问题

        这是潜在的问题源：如果每个 chunk 的 PCM16 数据长度不是 2 字节的倍数
        （16bit = 2 字节），连接后可能对齐错误
        """
        # 创建一个正常长度的音频
        normal_chunk = create_mock_api_audio_chunk(duration_ms=100)
        normal_pcm16 = base64.b64decode(normal_chunk['data'])

        print(f"\n✓ 正常 chunk PCM16 长度: {len(normal_pcm16)} 字节")
        print(f"  - 是否是 2 的倍数: {len(normal_pcm16) % 2 == 0}")

        # 验证长度是 2 的倍数（16bit 音频的基本要求）
        assert len(normal_pcm16) % 2 == 0, "PCM16 数据长度必须是 2 的倍数"

        # 转换验证
        wav_base64 = self.processor.pcm16_to_wav(normal_chunk['data'])
        assert wav_base64 is not None
        print(f"✓ 边界对齐测试通过")

    def test_api_response_simulation(self):
        """测试：完整模拟 API 响应处理流程"""
        # 模拟 chat.py 中的完整流程
        response_audio_chunks = []
        response_text_parts = []

        # 模拟 3 个流式响应 chunk
        for i in range(3):
            chunk = create_mock_api_audio_chunk(duration_ms=50)
            if 'transcript' in chunk:
                response_text_parts.append(chunk['transcript'])
            if 'data' in chunk:
                response_audio_chunks.append(chunk['data'])

        # 合并所有音频 chunk（按顺序连接）- chat.py:154
        response_audio = ''.join(response_audio_chunks) if response_audio_chunks else None

        # 合并所有文本 chunk（按顺序连接）- chat.py:156
        response_text = ''.join(response_text_parts) if response_text_parts else ""

        print(f"\n✓ 完整 API 响应模拟:")
        print(f"  - 音频 chunk 数量: {len(response_audio_chunks)}")
        print(f"  - 连接后音频 base64 长度: {len(response_audio)}")
        print(f"  - 文本内容: {response_text}")

        # 验证有音频数据
        assert response_audio is not None, "应该有音频数据"
        assert len(response_audio) > 0, "音频数据不应为空"

        # 模拟 chat.py:163-167 的转换流程
        if response_audio:
            try:
                wav_audio = self.processor.pcm16_to_wav(response_audio)
                assert wav_audio is not None, "转换后的 WAV 数据不应为 None"

                # 验证是有效的 WAV
                wav_bytes = base64.b64decode(wav_audio)
                assert wav_bytes[:4] == b"RIFF", "结果应该是有效的 WAV 格式"

                print(f"✓ 完整流程转换成功，WAV 大小: {len(wav_bytes)} 字节")
            except PCM16ConversionError as e:
                pytest.fail(f"完整流程中转换失败: {e}")

    def test_empty_and_null_chunks(self):
        """测试：处理空 chunk 或 null 数据"""
        # 测试空字符串
        with pytest.raises(PCM16ConversionError):
            self.processor.pcm16_to_wav("")

        # 测试只有一个有效 chunk
        valid_chunk = create_mock_api_audio_chunk(duration_ms=100)
        empty_chunks = ["", ""]  # 模拟可能的空 chunk

        all_chunks = empty_chunks + [valid_chunk['data']]
        response_audio = ''.join(all_chunks)

        # 即使前面有空字符串，连接后应该还是有效的
        assert response_audio == valid_chunk['data'], "空字符串连接不应影响数据"

        # 转换应该成功
        wav_base64 = self.processor.pcm16_to_wav(response_audio)
        assert wav_base64 is not None

        print(f"✓ 空 chunk 处理测试通过")

    def test_malformed_base64_in_chunks(self):
        """测试：chunk 中包含格式错误的 base64 数据"""
        # 正常 chunk
        normal_chunk = create_mock_api_audio_chunk(duration_ms=100)

        # 包含无效 base64 字符的 chunk（理论上 API 不应返回，但防御性测试）
        malformed_chunk_data = "invalid-base64-with-special-chars!!!"

        # 连接正常和异常的 chunk
        combined = normal_chunk['data'] + malformed_chunk_data

        print(f"\n✓ 测试格式错误的 base64 数据")
        print(f"  - 正常部分长度: {len(normal_chunk['data'])}")
        print(f"  - 异常部分: {malformed_chunk_data}")

        # 应该抛出异常
        with pytest.raises(PCM16ConversionError):
            self.processor.pcm16_to_wav(combined)

        print(f"✓ 异常处理正确，抛出了 PCM16ConversionError")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
