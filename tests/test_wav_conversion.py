"""
测试 WAV 转换功能
验证前端 PCM16 转 WAV 的逻辑是否正确
"""

import base64
import struct
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def create_wav_header(pcm_data_length: int, sample_rate: int = 24000) -> bytes:
    """
    创建 WAV 文件头

    Args:
        pcm_data_length: PCM 数据长度（字节）
        sample_rate: 采样率（默认 24000 Hz，OpenAI gpt-audio-mini 标准）

    Returns:
        WAV 文件头（44 字节）
    """
    wav_header = b''

    # RIFF 块 (12 字节)
    wav_header += b'RIFF'  # ChunkID
    wav_header += struct.pack('<I', 36 + pcm_data_length)  # ChunkSize (文件大小 - 8)
    wav_header += b'WAVE'  # Format

    # fmt 子块 (24 字节)
    wav_header += b'fmt '  # Subchunk1ID
    wav_header += struct.pack('<I', 16)  # Subchunk1Size (16 for PCM)
    wav_header += struct.pack('<H', 1)  # AudioFormat (1 = PCM)
    wav_header += struct.pack('<H', 1)  # NumChannels (1 = mono)
    wav_header += struct.pack('<I', sample_rate)  # SampleRate
    wav_header += struct.pack('<I', sample_rate * 2)  # ByteRate (SampleRate * NumChannels * BitsPerSample/8)
    wav_header += struct.pack('<H', 2)  # BlockAlign (NumChannels * BitsPerSample/8)
    wav_header += struct.pack('<H', 16)  # BitsPerSample

    # data 子块 (8 字节)
    wav_header += b'data'  # Subchunk2ID
    wav_header += struct.pack('<I', pcm_data_length)  # Subchunk2Size

    return wav_header


def generate_test_pcm16(duration_seconds: float = 1.0, sample_rate: int = 24000, frequency: int = 440) -> bytes:
    """
    生成测试用的 PCM16 音频数据（正弦波）

    Args:
        duration_seconds: 持续时间（秒）
        sample_rate: 采样率
        frequency: 频率（Hz）

    Returns:
        PCM16 字节数据
    """
    import math

    num_samples = int(sample_rate * duration_seconds)
    pcm_data = bytearray()

    for i in range(num_samples):
        t = i / sample_rate
        # 生成正弦波，幅度为最大值的 50%
        sample = int(math.sin(2 * math.pi * frequency * t) * 16383)
        # 打包为 16-bit little-endian
        pcm_data.extend(struct.pack('<h', sample))

    return bytes(pcm_data)


def pcm16_to_wav_base64(pcm16_bytes: bytes, sample_rate: int = 24000) -> str:
    """
    将 PCM16 字节数据转换为 WAV 格式的 base64

    Args:
        pcm16_bytes: PCM16 字节数据
        sample_rate: 采样率

    Returns:
        base64 编码的 WAV 数据
    """
    # 创建 WAV 头
    wav_header = create_wav_header(len(pcm16_bytes), sample_rate)

    # 组合头部和数据
    wav_data = wav_header + pcm16_bytes

    # 转换为 base64
    return base64.b64encode(wav_data).decode('utf-8')


def test_wav_header_format():
    """测试：WAV 文件头格式正确"""
    header = create_wav_header(1000)  # 1000 字节的 PCM 数据

    # 验证长度
    assert len(header) == 44, f"WAV 头部应该是 44 字节，实际 {len(header)}"

    # 验证 RIFF 标识
    assert header[0:4] == b'RIFF', "ChunkID 应该是 'RIFF'"
    assert header[8:12] == b'WAVE', "Format 应该是 'WAVE'"

    # 验证 fmt 子块
    assert header[12:16] == b'fmt ', "Subchunk1ID 应该是 'fmt '"
    assert struct.unpack('<I', header[16:20])[0] == 16, "Subchunk1Size 应该是 16"
    assert struct.unpack('<H', header[20:22])[0] == 1, "AudioFormat 应该是 1 (PCM)"
    assert struct.unpack('<H', header[22:24])[0] == 1, "NumChannels 应该是 1 (mono)"

    # 验证采样率
    sample_rate = struct.unpack('<I', header[24:28])[0]
    assert sample_rate == 24000, f"SampleRate 应该是 24000，实际 {sample_rate}"

    # 验证 ByteRate
    byte_rate = struct.unpack('<I', header[28:32])[0]
    assert byte_rate == 48000, f"ByteRate 应该是 48000，实际 {byte_rate}"

    # 验证 BlockAlign
    block_align = struct.unpack('<H', header[32:34])[0]
    assert block_align == 2, f"BlockAlign 应该是 2，实际 {block_align}"

    # 验证 BitsPerSample
    bits_per_sample = struct.unpack('<H', header[34:36])[0]
    assert bits_per_sample == 16, f"BitsPerSample 应该是 16，实际 {bits_per_sample}"

    # 验证 data 子块
    assert header[36:40] == b'data', "Subchunk2ID 应该是 'data'"

    print("✓ WAV 头部格式测试通过")


def test_pcm16_to_wav_conversion():
    """测试：PCM16 转 WAV 转换"""
    # 生成测试数据
    pcm_data = generate_test_pcm16(duration_seconds=0.1)  # 0.1 秒

    # 转换
    wav_base64 = pcm16_to_wav_base64(pcm_data)

    # 验证 base64 有效
    try:
        wav_data = base64.b64decode(wav_base64)
    except Exception as e:
        raise AssertionError(f"base64 解码失败: {e}")

    # 验证 WAV 格式
    assert wav_data[0:4] == b'RIFF', "应该是有效的 WAV 文件"
    assert wav_data[8:12] == b'WAVE', "应该是有效的 WAVE 格式"

    # 验证数据完整性
    header_len = 44
    expected_pcm_len = len(pcm_data)
    actual_pcm_len = len(wav_data) - header_len

    assert actual_pcm_len == expected_pcm_len, \
        f"PCM 数据长度不匹配: 预期 {expected_pcm_len}, 实际 {actual_pcm_len}"

    print("✓ PCM16 转 WAV 转换测试通过")


def test_wav_file_creation():
    """测试：创建可播放的 WAV 文件"""
    import tempfile

    # 生成测试音频
    pcm_data = generate_test_pcm16(duration_seconds=0.5, frequency=440)  # 440Hz A4 音符
    wav_base64 = pcm16_to_wav_base64(pcm_data)

    # 解码
    wav_data = base64.b64decode(wav_base64)

    # 写入临时文件
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        temp_file = f.name
        f.write(wav_data)

    try:
        # 验证文件大小
        file_size = os.path.getsize(temp_file)
        assert file_size > 0, "WAV 文件大小应该大于 0"

        # 读取并验证头部
        with open(temp_file, 'rb') as f:
            header = f.read(44)
            assert header[0:4] == b'RIFF', "文件应该以 RIFF 开头"
            assert header[8:12] == b'WAVE', "格式应该是 WAVE"

        print(f"✓ WAV 文件创建测试通过 (文件: {temp_file}, 大小: {file_size} 字节)")
    finally:
        # 清理
        if os.path.exists(temp_file):
            os.remove(temp_file)


def test_save_test_wav_to_static():
    """测试：保存测试 WAV 到 static 目录供浏览器测试"""
    # 生成测试音频（1秒 440Hz 正弦波）
    pcm_data = generate_test_pcm16(duration_seconds=1.0, frequency=440)
    wav_base64 = pcm16_to_wav_base64(pcm_data)
    wav_data = base64.b64decode(wav_base64)

    # 保存到 static 目录
    static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static')
    os.makedirs(static_dir, exist_ok=True)

    test_file = os.path.join(static_dir, 'test-sine-440hz.wav')
    with open(test_file, 'wb') as f:
        f.write(wav_data)

    print(f"✓ 测试 WAV 文件已保存到: {test_file}")


def test_different_sample_rates():
    """测试：不同采样率的 WAV 头部"""
    for sample_rate in [16000, 24000, 44100, 48000]:
        header = create_wav_header(1000, sample_rate)

        # 验证采样率
        actual_rate = struct.unpack('<I', header[24:28])[0]
        assert actual_rate == sample_rate, \
            f"采样率不匹配: 预期 {sample_rate}, 实际 {actual_rate}"

        # 验证 ByteRate
        expected_byte_rate = sample_rate * 2
        actual_byte_rate = struct.unpack('<I', header[28:32])[0]
        assert actual_byte_rate == expected_byte_rate, \
            f"ByteRate 不匹配: 预期 {expected_byte_rate}, 实际 {actual_byte_rate}"

    print("✓ 不同采样率测试通过")


if __name__ == "__main__":
    print("运行 WAV 转换测试...\n")

    test_wav_header_format()
    test_pcm16_to_wav_conversion()
    test_wav_file_creation()
    test_save_test_wav_to_static()
    test_different_sample_rates()

    print("\n所有测试通过!")
