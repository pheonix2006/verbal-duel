"""
音频处理模块测试
使用 TDD 方法定位 ffmpeg 音频转换问题
"""

import base64
import io
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from backend.audio import AudioProcessor


class TestAudioProcessor:
    """音频处理器测试"""

    def setup_method(self):
        """每个测试方法前的设置"""
        self.processor = AudioProcessor()

    def test_processor_initialization(self):
        """测试：音频处理器能够正确初始化"""
        assert self.processor is not None
        assert hasattr(self.processor, 'convert_to_wav')

    def test_ffmpeg_path_configured(self):
        """测试：ffmpeg 路径是否正确配置"""
        from pydub import AudioSegment

        converter = AudioSegment.converter
        assert converter is not None, "ffmpeg 路径未配置"
        assert os.path.exists(converter), f"ffmpeg 不存在于路径: {converter}"
        print(f"\n✓ ffmpeg 路径: {converter}")

    def test_decode_base64(self):
        """测试：base64 解码功能"""
        # 创建测试数据
        original_data = b"test_audio_data"
        base64_data = base64.b64encode(original_data).decode("utf-8")

        # 解码
        decoded = self.processor.decode_base64(base64_data)
        assert decoded == original_data

    def test_decode_base64_with_data_uri(self):
        """测试：处理带 data URI 前缀的 base64"""
        original_data = b"test_audio_data"
        base64_data = "data:audio/webm;base64," + base64.b64encode(original_data).decode("utf-8")

        decoded = self.processor.decode_base64(base64_data)
        assert decoded == original_data

    def test_encode_base64(self):
        """测试：base64 编码功能"""
        data = b"test_audio_data"
        encoded = self.processor.encode_base64(data)

        assert isinstance(encoded, str)
        decoded = base64.b64decode(encoded)
        assert decoded == data

    def test_convert_wav_to_wav_passthrough(self):
        """测试：WAV 格式应该直接通过，无需转换"""
        # 创建一个简单的 WAV 文件头
        wav_header = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xAC\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
        wav_data = wav_header + b"\x00" * 100

        result = self.processor.convert_to_wav(wav_data, "wav")
        assert result is not None
        assert result == wav_data  # WAV 应该直接返回

    def test_convert_webm_to_wav(self):
        """测试：webm 格式转换为 WAV（这是核心测试）"""
        # 检查 ffmpeg 是否可用
        from pydub import AudioSegment
        if AudioSegment.converter is None:
            pytest.skip("ffmpeg 未配置")

        # 创建一个小的 webm 测试音频
        # 由于我们无法在测试中生成真实 webm，我们用一个简单的方式
        # 实际上，我们需要一个真实的 webm 文件来测试

        # 先检查 pydub 是否可用
        from backend.audio import PYDUB_AVAILABLE
        if not PYDUB_AVAILABLE:
            pytest.skip("pydub 未安装")

        # 检查 ffmpeg 是否真的能工作
        try:
            # 创建一个 1 秒的静音音频用于测试
            audio = AudioSegment.silent(duration=1000)  # 1000ms = 1秒

            # 导出为 webm 格式（内存中）
            webm_buffer = io.BytesIO()
            audio.export(webm_buffer, format="webm")
            webm_data = webm_buffer.getvalue()

            print(f"\n✓ 生成了测试 webm 数据，大小: {len(webm_data)} 字节")

            # 尝试转换回 WAV
            wav_data = self.processor.convert_to_wav(webm_data, "webm")

            assert wav_data is not None, "webm 到 WAV 转换失败"
            assert len(wav_data) > 0, "转换后的 WAV 数据为空"
            assert wav_data[:4] == b"RIFF", "转换后的数据不是有效的 WAV 格式"
            print(f"✓ 转换成功，WAV 大小: {len(wav_data)} 字节")

        except Exception as e:
            pytest.fail(f"webm 转换失败: {e}")

    def test_process_input_audio_full_flow(self):
        """测试：完整的输入音频处理流程（base64 webm -> base64 wav）"""
        from backend.audio import PYDUB_AVAILABLE
        if not PYDUB_AVAILABLE:
            pytest.skip("pydub 未安装")

        try:
            # 创建测试音频
            from pydub import AudioSegment
            audio = AudioSegment.silent(duration=500)

            # 转为 webm
            webm_buffer = io.BytesIO()
            audio.export(webm_buffer, format="webm")
            webm_bytes = webm_buffer.getvalue()

            # 编码为 base64
            base64_webm = base64.b64encode(webm_bytes).decode("utf-8")

            # 处理
            result = self.processor.process_input_audio(base64_webm, "webm")

            assert result is not None, "process_input_audio 返回 None"
            assert isinstance(result, str), "结果应该是字符串"

            # 验证是有效的 base64
            decoded = base64.b64decode(result)
            assert decoded[:4] == b"RIFF", "结果不是有效的 WAV 格式"
            print(f"✓ 完整流程测试通过")

        except Exception as e:
            pytest.fail(f"完整流程测试失败: {e}")

    def test_validate_audio_data(self):
        """测试：音频数据验证"""
        # 有效的 base64 音频数据
        valid_data = base64.b64encode(b"test_audio_data").decode("utf-8")
        assert self.processor.validate_audio_data(valid_data) is True

        # 无效数据
        assert self.processor.validate_audio_data("") is False
        assert self.processor.validate_audio_data("abc") is False


def test_ffmpeg_executable_exists():
    """测试：ffmpeg 可执行文件是否存在"""
    from pydub import AudioSegment
    from pydub.utils import which

    converter = AudioSegment.converter

    # 检查 converter 是否设置
    if converter is None or converter == "ffmpeg":
        # 尝试使用 which 查找
        converter = which("ffmpeg")

    assert converter is not None, "未找到 ffmpeg"
    assert os.path.exists(converter), f"ffmpeg 不存在于: {converter}"
    print(f"\n✓ ffmpeg 可执行文件: {converter}")


def test_pydub_can_create_audio():
    """测试：pydub 能否创建和操作音频"""
    from pydub import AudioSegment

    # 创建一个静音音频
    audio = AudioSegment.silent(duration=100)
    assert len(audio) == 100
    # frame_rate 可能因系统而异，只验证音频存在即可
    assert audio.frame_rate > 0


def test_pydub_can_convert_formats():
    """测试：pydub 能否转换音频格式"""
    from pydub import AudioSegment

    # 创建音频
    audio = AudioSegment.silent(duration=100)

    # 尝试导出为不同格式
    formats_to_test = ["wav", "mp3", "ogg"]

    for fmt in formats_to_test:
        try:
            buffer = io.BytesIO()
            audio.export(buffer, format=fmt)
            result = buffer.getvalue()
            assert len(result) > 0, f"导出 {fmt} 格式失败"
            print(f"\n✓ {fmt} 格式支持: {len(result)} 字节")
        except Exception as e:
            pytest.fail(f"导出 {fmt} 格式失败: {e}")


def test_end_to_end_chat_request():
    """测试：模拟前端 /chat 请求的完整流程"""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from pydub import AudioSegment
    import io

    # 创建测试音频（模拟浏览器录音）
    audio = AudioSegment.silent(duration=500)
    webm_buffer = io.BytesIO()
    audio.export(webm_buffer, format="webm")
    webm_bytes = webm_buffer.getvalue()

    # 模拟前端 blobToBase64 函数的处理方式
    # 前端使用: reader.readAsDataURL(blob) -> "data:audio/webm;base64,GkXfo..."
    import base64
    data_uri = "data:audio/webm;base64," + base64.b64encode(webm_bytes).decode("utf-8")

    # 后端会提取 base64 部分（split(',')[1]）
    base64_audio = data_uri.split(',')[1]

    print(f"\n✓ 模拟前端 webm 音频，大小: {len(webm_bytes)} 字节")
    print(f"✓ Base64 编码后长度: {len(base64_audio)} 字符")

    # 使用 AudioProcessor 处理
    # 先重置单例，确保使用最新代码
    from backend import audio
    audio._audio_processor = None
    processor = audio.get_audio_processor()

    # 这就是前端发送的格式
    result = processor.process_input_audio(base64_audio, "webm")

    assert result is not None, "process_input_audio 返回 None"
    assert isinstance(result, str), "结果应该是字符串"

    # 验证是有效的 base64
    decoded = base64.b64decode(result)
    assert len(decoded) > 0, "解码后数据为空"
    assert decoded[:4] == b"RIFF", f"结果不是有效的 WAV 格式，前4字节: {decoded[:4]}"
    print(f"✓ 转换成功，WAV 大小: {len(decoded)} 字节")


class TestPCM16ToWav:
    """测试 PCM16 转 WAV 功能"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # 重置单例
        from backend import audio
        audio._audio_processor = None
        self.processor = audio.get_audio_processor()

    def test_pcm16_to_wav_method_exists(self):
        """测试：pcm16_to_wav 方法存在"""
        assert hasattr(self.processor, 'pcm16_to_wav'), "AudioProcessor 应该有 pcm16_to_wav 方法"

    def test_pcm16_to_wav_basic(self):
        """测试：基本的 PCM16 转 WAV 转换"""
        from pydub import AudioSegment
        from backend.audio import PYDUB_AVAILABLE

        if not PYDUB_AVAILABLE:
            pytest.skip("pydub 未安装")

        # 创建测试音频（24000 Hz, 单声道, 16bit - 与 OpenAI 返回格式一致）
        audio = AudioSegment.silent(duration=500, frame_rate=24000)
        audio = audio.set_channels(1)  # 单声道
        audio = audio.set_sample_width(2)  # 16bit = 2 字节

        # 导出为 PCM16 原始数据
        pcm16_buffer = io.BytesIO()
        audio.export(pcm16_buffer, format="s16le", codec="pcm_s16le")
        pcm16_bytes = pcm16_buffer.getvalue()

        # 编码为 base64（模拟 API 返回）
        pcm16_base64 = base64.b64encode(pcm16_bytes).decode("utf-8")

        print(f"\n✓ 创建测试 PCM16 数据，大小: {len(pcm16_bytes)} 字节")

        # 调用转换方法
        result = self.processor.pcm16_to_wav(pcm16_base64)

        assert result is not None, "pcm16_to_wav 返回 None"
        assert isinstance(result, str), "结果应该是字符串"

        # 验证是有效的 WAV base64
        wav_bytes = base64.b64decode(result)
        assert wav_bytes[:4] == b"RIFF", "结果应该是有效的 WAV 格式"
        assert wav_bytes[8:12] == b"WAVE", "WAVE 标识应该存在"
        print(f"✓ PCM16 转 WAV 成功，WAV 大小: {len(wav_bytes)} 字节")

    def test_pcm16_to_wav_with_empty_data(self):
        """测试：空数据应该返回 None 或抛出异常"""
        result = self.processor.pcm16_to_wav("")
        assert result is None, "空数据应该返回 None"

    def test_pcm16_to_wav_with_invalid_base64(self):
        """测试：无效的 base64 数据应该返回 None"""
        result = self.processor.pcm16_to_wav("not-valid-base64!!!")
        assert result is None, "无效的 base64 应该返回 None"

    def test_pcm16_to_wav_format_parameters(self):
        """测试：转换后的 WAV 文件参数正确（24000 Hz, 单声道, 16bit）"""
        from pydub import AudioSegment
        from backend.audio import PYDUB_AVAILABLE

        if not PYDUB_AVAILABLE:
            pytest.skip("pydub 未安装")

        # 创建测试音频
        audio = AudioSegment.silent(duration=500, frame_rate=24000)
        audio = audio.set_channels(1)
        audio = audio.set_sample_width(2)

        # 导出为 PCM16
        pcm16_buffer = io.BytesIO()
        audio.export(pcm16_buffer, format="s16le", codec="pcm_s16le")
        pcm16_base64 = base64.b64encode(pcm16_buffer.getvalue()).decode("utf-8")

        # 转换为 WAV
        wav_base64 = self.processor.pcm16_to_wav(pcm16_base64)
        wav_bytes = base64.b64decode(wav_base64)

        # 验证 WAV 头部参数
        # 字节 20-21: AudioFormat (1 = PCM)
        audio_format = int.from_bytes(wav_bytes[20:22], 'little')
        assert audio_format == 1, f"AudioFormat 应该是 1 (PCM)，实际是 {audio_format}"

        # 字节 22-23: NumChannels (1 = 单声道)
        num_channels = int.from_bytes(wav_bytes[22:24], 'little')
        assert num_channels == 1, f"NumChannels 应该是 1，实际是 {num_channels}"

        # 字节 24-27: SampleRate (24000 Hz)
        sample_rate = int.from_bytes(wav_bytes[24:28], 'little')
        assert sample_rate == 24000, f"SampleRate 应该是 24000，实际是 {sample_rate}"

        # 字节 34-35: BitsPerSample (16)
        bits_per_sample = int.from_bytes(wav_bytes[34:36], 'little')
        assert bits_per_sample == 16, f"BitsPerSample 应该是 16，实际是 {bits_per_sample}"

        print(f"✓ WAV 格式参数验证通过")

    def test_pcm16_to_wav_full_roundtrip(self):
        """测试：完整的 PCM16 -> WAV -> 可播放的 WAV"""
        from pydub import AudioSegment
        from backend.audio import PYDUB_AVAILABLE

        if not PYDUB_AVAILABLE:
            pytest.skip("pydub 未安装")

        # 创建测试音频（带一些内容，不只是静音）
        audio = AudioSegment.silent(duration=300, frame_rate=24000)
        audio = audio.set_channels(1)
        audio = audio.set_sample_width(2)

        # 导出为 PCM16
        pcm16_buffer = io.BytesIO()
        audio.export(pcm16_buffer, format="s16le", codec="pcm_s16le")
        pcm16_base64 = base64.b64encode(pcm16_buffer.getvalue()).decode("utf-8")

        # 转换为 WAV
        wav_base64 = self.processor.pcm16_to_wav(pcm16_base64)
        wav_bytes = base64.b64decode(wav_base64)

        # 验证 WAV 可以被 pydub 加载
        try:
            loaded_audio = AudioSegment.from_file(io.BytesIO(wav_bytes), format="wav")
            assert loaded_audio.frame_rate == 24000
            assert loaded_audio.channels == 1
            assert loaded_audio.sample_width == 2
            assert len(loaded_audio) == 300  # 300ms
            print(f"✓ 完整往返测试通过，WAV 可正常加载")
        except Exception as e:
            pytest.fail(f"生成的 WAV 无法被 pydub 加载: {e}")

    def test_pcm16_to_wav_returns_none_on_invalid_data(self):
        """测试：当 PCM16 数据无效时，pcm16_to_wav 应该返回 None"""
        # 这个测试验证当前行为：无效数据返回 None
        # 后续我们会修改这个行为为抛出异常

        # 无效的 PCM16 数据（太短）
        invalid_pcm16 = "abc"  # base64 编码后太短，无法构成有效音频

        result = self.processor.pcm16_to_wav(invalid_pcm16)

        # 当前实现返回 None
        assert result is None, "无效数据当前应该返回 None"

    def test_pcm16_to_wav_raises_exception_on_conversion_failure(self):
        """测试：当 PCM16 转 WAV 失败时，应该抛出异常而非返回 None"""
        from backend.audio import PCM16ConversionError

        # 创建一个会导致转换失败的场景
        # 方式：使用数据长度不是 (sample_width * channels) 倍数的数据
        # sample_width=2, channels=1, 所以数据长度应该是 2 的倍数
        # 使用 3 字节的数据会引发 ValueError
        import base64
        invalid_pcm16 = base64.b64encode(b"\x00\x01\x02").decode("utf-8")

        # 修改后应该抛出异常
        with pytest.raises(PCM16ConversionError) as exc_info:
            self.processor.pcm16_to_wav(invalid_pcm16)

        # 验证异常消息包含有用信息
        assert "PCM16 转 WAV 失败" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
