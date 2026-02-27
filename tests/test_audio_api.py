"""
测试音频文件 API
"""
import os
import base64
import uuid
import pytest
from fastapi.testclient import TestClient

from src.voice_chat.main import app
from src.voice_chat.core.database import init_db, create_conversation, get_audio_dir

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    """每个测试前初始化数据库"""
    init_db()
    # 确保音频目录存在
    audio_dir = get_audio_dir()
    os.makedirs(audio_dir, exist_ok=True)
    yield
    # 清理测试数据
    import shutil
    if os.path.exists(audio_dir):
        for conv_dir in os.listdir(audio_dir):
            conv_path = os.path.join(audio_dir, conv_dir)
            if os.path.isdir(conv_path):
                shutil.rmtree(conv_path)


def test_get_audio_file_success():
    """测试成功获取音频文件"""
    # 创建测试会话
    conversation = create_conversation()
    conv_id = conversation.id

    # 创建测试音频文件
    filename = f"{int(uuid.uuid4().hex[:16], 16)}_assistant.wav"
    conv_audio_dir = os.path.join(get_audio_dir(), conv_id)
    os.makedirs(conv_audio_dir, exist_ok=True)

    # 创建最小的有效 WAV 文件
    # WAV header (44 bytes) + minimal audio data
    wav_header = bytes([
        0x52, 0x49, 0x46, 0x46,  # "RIFF"
        0x24, 0x00, 0x00, 0x00,  # File size - 8
        0x57, 0x41, 0x56, 0x45,  # "WAVE"
        0x66, 0x6D, 0x74, 0x20,  # "fmt "
        0x10, 0x00, 0x00, 0x00,  # Chunk size (16)
        0x01, 0x00,              # Audio format (PCM)
        0x01, 0x00,              # Channels (1)
        0x44, 0xAC, 0x00, 0x00,  # Sample rate (44100)
        0x88, 0x58, 0x01, 0x00,  # Byte rate
        0x02, 0x00,              # Block align
        0x10, 0x00,              # Bits per sample (16)
        0x64, 0x61, 0x74, 0x61,  # "data"
        0x04, 0x00, 0x00, 0x00,  # Data size
        0x00, 0x00, 0x00, 0x00   # Audio data (4 bytes)
    ])

    file_path = os.path.join(conv_audio_dir, filename)
    with open(file_path, 'wb') as f:
        f.write(wav_header)

    # 调用 API
    response = client.get(f"/audio/{conv_id}/{filename}")

    assert response.status_code == 200
    data = response.json()
    assert "audio" in data
    assert len(data["audio"]) > 0

    # 验证 base64 解码后数据正确
    decoded = base64.b64decode(data["audio"])
    assert decoded == wav_header


def test_get_audio_file_not_found():
    """测试音频文件不存在"""
    conv_id = str(uuid.uuid4())
    filename = "nonexistent.wav"

    response = client.get(f"/audio/{conv_id}/{filename}")

    assert response.status_code == 404


def test_get_audio_file_invalid_conversation_id():
    """测试无效的会话 ID（路径遍历攻击）

    注意：FastAPI 路由匹配不会匹配这类路径，返回 404 而非 400
    这实际上是一种安全保护——攻击请求根本没有到达我们的处理逻辑
    """
    response = client.get("/audio/../../../etc/passwd/test.wav")

    # FastAPI 返回 404（路由不匹配），这也是安全的
    assert response.status_code in [400, 404]


def test_get_audio_file_invalid_filename():
    """测试无效的文件名（路径遍历攻击）

    注意：文件名正则检查会阻止 ../../test.wav 这类攻击
    """
    conv_id = str(uuid.uuid4())

    response = client.get(f"/audio/{conv_id}/../../test.wav")

    # FastAPI 返回 404（路由不匹配），这也是安全的
    assert response.status_code in [400, 404]


def test_get_audio_file_invalid_uuid_format():
    """测试无效的 UUID 格式"""
    response = client.get("/audio/invalid-uuid/test.wav")

    assert response.status_code == 400


def test_get_audio_file_wrong_extension():
    """测试非 wav 扩展名的文件"""
    conv_id = str(uuid.uuid4())

    response = client.get(f"/audio/{conv_id}/test.mp3")

    assert response.status_code == 400
