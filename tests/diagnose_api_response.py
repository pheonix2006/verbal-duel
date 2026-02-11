"""
OpenRouter API 流式响应格式诊断脚本

用于验证 gpt-audio-mini 模型返回的 delta.audio 的数据结构。
根据 OpenAI 社区反馈，audio 应该是 dict 类型，不是对象。
"""

import os
import json
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
import sys
sys.path.insert(0, str(project_root))

try:
    from openai import OpenAI
except ImportError:
    print("错误: openai 包未安装")
    print("请运行: uv pip install openai")
    sys.exit(1)


def load_config():
    """加载配置文件"""
    config_path = project_root / "config.json"
    if not config_path.exists():
        print(f"错误: 配置文件不存在: {config_path}")
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def diagnose_streaming_response():
    """诊断流式响应的数据结构"""

    config = load_config()
    api_key = config.get("openrouter_api_key")
    if not api_key:
        print("错误: config.json 中未找到 openrouter_api_key")
        sys.exit(1)

    print("=" * 60)
    print("OpenRouter API 流式响应诊断")
    print("=" * 60)
    print(f"API Key: {api_key[:20]}...")
    print()

    # 初始化 OpenAI 客户端（指向 OpenRouter）
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )

    print("发送测试请求...")
    print("-" * 60)

    # 发送简单的测试请求
    # gpt-audio-mini 要求输入或输出必须包含音频
    # 使用 modalities 参数指定输出格式
    stream = client.chat.completions.create(
        model="openai/gpt-audio-mini",
        modalities=["text", "audio"],  # 关键：指定输出模态
        audio={"voice": "alloy", "format": "pcm16"},  # 音频参数 - 流式模式必须用 pcm16
        messages=[
            {"role": "user", "content": "Hello! Please respond briefly."}
        ],
        stream=True,
        stream_options={"include_usage": True},
    )

    chunk_count = 0
    audio_chunks_found = 0
    audio_data_chunks_found = 0
    transcript_chunks = []
    data_chunks = []

    print("\n" + "=" * 60)
    print("开始分析流式响应块...")
    print("=" * 60 + "\n")

    for chunk in stream:
        chunk_count += 1

        # 只在第一个块详细分析
        if chunk_count <= 3:
            print(f"\n[Chunk {chunk_count}] 基本结构:")
            print(f"  - chunk 类型: {type(chunk)}")
            print(f"  - chunk.id: {chunk.id}")
            print(f"  - chunk.choices 长度: {len(chunk.choices)}")

            if len(chunk.choices) > 0:
                choice = chunk.choices[0]
                print(f"\n[Chunk {chunk_count}] choices[0]:")
                print(f"  - choice 类型: {type(choice)}")
                print(f"  - choice.index: {choice.index}")
                print(f"  - choice.delta 类型: {type(choice.delta)}")
                print(f"  - choice.delta 属性: {dir(choice.delta)}")

                delta = choice.delta

                # 检查 delta 的属性
                print(f"\n[Chunk {chunk_count}] delta 属性检查:")
                print(f"  - hasattr(delta, 'content'): {hasattr(delta, 'content')}")
                print(f"  - hasattr(delta, 'audio'): {hasattr(delta, 'audio')}")
                print(f"  - hasattr(delta, 'role'): {hasattr(delta, 'role')}")

                # 检查 content
                if hasattr(delta, 'content') and delta.content:
                    print(f"  - delta.content: '{delta.content}'")

                # 关键检查: audio 的类型和结构
                if hasattr(delta, 'audio') and delta.audio:
                    print(f"\n[Chunk {chunk_count}] delta.audio 分析:")
                    audio = delta.audio
                    print(f"  - audio 类型: {type(audio)}")
                    print(f"  - audio 值: {repr(audio)}")

                    # 如果是字典
                    if isinstance(audio, dict):
                        print(f"  - audio 是 dict，keys: {audio.keys()}")
                        if 'transcript' in audio:
                            print(f"  - audio['transcript']: '{audio['transcript']}'")
                        if 'data' in audio:
                            data = audio['data']
                            print(f"  - audio['data'] 类型: {type(data)}")
                            print(f"  - audio['data'] 长度: {len(data) if data else 0}")
                            if len(data) > 100:
                                print(f"  - audio['data'] 前50字符: {data[:50]}...")
                            else:
                                print(f"  - audio['data']: {data}")

                    # 如果是对象
                    elif hasattr(audio, '__dict__'):
                        print(f"  - audio 是对象，属性: {dir(audio)}")
                        if hasattr(audio, 'transcript'):
                            print(f"  - audio.transcript: '{audio.transcript}'")
                        if hasattr(audio, 'data'):
                            data = audio.data
                            print(f"  - audio.data 类型: {type(data)}")
                            print(f"  - audio.data 长度: {len(data) if data else 0}")

                    audio_chunks_found += 1

                # 打印原始的 delta.model_dump (如果存在)
                if hasattr(delta, 'model_dump'):
                    print(f"\n[Chunk {chunk_count}] delta.model_dump():")
                    dump = delta.model_dump()
                    for key, value in dump.items():
                        if key == 'data' and isinstance(value, str) and len(value) > 50:
                            print(f"  - {key}: <str, 长度={len(value)}>")
                        elif key == 'data' and isinstance(value, str):
                            print(f"  - {key}: '{value}'")
                        else:
                            print(f"  - {key}: {value}")

            print("-" * 60)

        # 后续块只统计
        else:
            if len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                if hasattr(delta, 'audio') and delta.audio:
                    audio = delta.audio
                    audio_chunks_found += 1
                    if isinstance(audio, dict):
                        if 'transcript' in audio:
                            transcript_chunks.append(audio['transcript'])
                        if 'data' in audio:
                            data_chunks.append(audio['data'])
                            audio_data_chunks_found += 1
                            # 打印第一个包含 data 的 chunk
                            if audio_data_chunks_found == 1:
                                print("\n[发现包含 data 的 chunk]:")
                                print(f"  - chunk index: {chunk_count}")
                                print(f"  - audio keys: {audio.keys()}")
                                print(f"  - audio['data'] 长度: {len(audio['data'])}")
                                print(f"  - audio['data'] 前100字符: {audio['data'][:100]}...")

    print("\n" + "=" * 60)
    print("诊断总结")
    print("=" * 60)
    print(f"总 chunk 数: {chunk_count}")
    print(f"包含 audio 的 chunk 数: {audio_chunks_found}")
    print(f"包含 audio.data 的 chunk 数: {audio_data_chunks_found}")
    print(f"收集到的 transcript 长度: {sum(len(t) for t in transcript_chunks)} 字符")
    print(f"收集到的 data chunk 数: {len(data_chunks)}")
    if data_chunks:
        print(f"收集到的 data 总长度: {sum(len(d) for d in data_chunks)} 字符")
    print()


def test_different_access_patterns():
    """测试不同的访问方式"""

    config = load_config()
    api_key = config.get("openrouter_api_key")

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )

    print("\n" + "=" * 60)
    print("测试不同的 audio 访问方式")
    print("=" * 60 + "\n")

    stream = client.chat.completions.create(
        model="openai/gpt-audio-mini",
        modalities=["text", "audio"],  # 关键：指定输出模态
        audio={"voice": "alloy", "format": "pcm16"},  # 音频参数 - 流式模式必须用 pcm16
        messages=[
            {"role": "user", "content": "Say hello"}
        ],
        stream=True,
    )

    print("测试访问模式:\n")

    for chunk in stream:
        if len(chunk.choices) > 0:
            delta = chunk.choices[0].delta

            if hasattr(delta, 'audio'):
                audio = delta.audio

                # 模式 1: 字典访问
                print("模式 1 - 字典访问:")
                if isinstance(audio, dict):
                    if 'transcript' in audio:
                        print(f"  audio['transcript'] = '{audio['transcript']}'")
                    if 'data' in audio:
                        data = audio['data']
                        print(f"  audio['data'] 长度 = {len(data)}")
                else:
                    print("  audio 不是 dict 类型")
                print()

                # 模式 2: 属性访问
                print("模式 2 - 属性访问:")
                try:
                    if hasattr(audio, 'transcript'):
                        print(f"  audio.transcript = '{audio.transcript}'")
                    else:
                        print("  audio 没有 transcript 属性")
                except Exception as e:
                    print(f"  访问 audio.transcript 失败: {e}")

                try:
                    if hasattr(audio, 'data'):
                        print(f"  audio.data 存在，类型 = {type(audio.data)}")
                    else:
                        print("  audio 没有 data 属性")
                except Exception as e:
                    print(f"  访问 audio.data 失败: {e}")
                print()

                # 模式 3: getattr 访问
                print("模式 3 - getattr 访问:")
                transcript = getattr(audio, 'transcript', None)
                data = getattr(audio, 'data', None)
                print(f"  getattr(audio, 'transcript', None) = {repr(transcript)}")
                print(f"  getattr(audio, 'data', None) = {type(data)}")
                print()

                # 只需要第一个 audio chunk 就够了
                break


if __name__ == "__main__":
    try:
        diagnose_streaming_response()
        test_different_access_patterns()
    except Exception as e:
        print(f"\n发生错误: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
