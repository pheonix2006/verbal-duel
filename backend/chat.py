"""
聊天核心逻辑模块
处理与 OpenRouter API 的通信
"""

import base64
import logging
from typing import List, Dict, Optional, Tuple
from openai import OpenAI

from .config import get_config
from .audio import get_audio_processor, PCM16ConversionError

# 禁用 OpenAI 库的详细日志输出
logging.getLogger("openai").setLevel(logging.WARNING)
logging.getLogger("openai._base_client").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

# 直接文件日志
DEBUG_LOG = "E:\\Project\\English\\chat_debug.log"

def write_chat_debug(msg):
    """直接写入聊天调试日志"""
    with open(DEBUG_LOG, "a", encoding="utf-8") as f:
        f.write(f"{msg}\n")
    print(f"[CHAT DEBUG] {msg}")


class ChatManager:
    """聊天管理器"""

    def __init__(self):
        """初始化聊天管理器"""
        self.config = get_config()
        self.audio_processor = get_audio_processor()
        self.client = None
        self._init_client()
        self.conversation_history: List[Dict] = []

    def _init_client(self) -> None:
        """初始化 OpenAI 客户端（连接到 OpenRouter）"""
        api_key = self.config.openrouter_api_key

        if not api_key:
            print("警告: 未设置 OpenRouter API Key")
            self.client = None
            return

        try:
            import httpx
            # 创建禁用详细日志的 httpx 客户端
            http_client = httpx.Client(
                timeout=httpx.Timeout(60.0, connect=10.0),
            )

            self.client = OpenAI(
                base_url=self.config.openrouter_base_url,
                api_key=api_key,
                http_client=http_client
            )
        except Exception as e:
            print(f"初始化 OpenAI 客户端失败: {e}")
            self.client = None

    def _prepare_messages(
        self,
        audio_base64: str,
        system_prompt: Optional[str] = None
    ) -> List[Dict]:
        """
        准备 API 请求的消息列表

        Args:
            audio_base64: WAV 格式的 base64 编码音频
            system_prompt: 系统提示词

        Returns:
            消息列表
        """
        messages = []

        # 添加系统提示词
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        else:
            messages.append({
                "role": "system",
                "content": self.config.default_system_prompt
            })

        # 添加历史消息
        messages.extend(self.conversation_history)

        # 添加当前用户消息（音频）
        messages.append({
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": ""
                },
                {
                    "type": "input_audio",
                    "input_audio": {
                        "data": audio_base64,
                        "format": "wav"
                    }
                }
            ]
        })

        return messages

    def chat(
        self,
        audio_base64: str,
        system_prompt: Optional[str] = None
    ) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        发送聊天请求

        Args:
            audio_base64: base64 编码的音频数据
            system_prompt: 系统提示词（可选）

        Returns:
            (response_audio_base64, response_text, error_message)
            如果成功，error_message 为 None
            如果失败，response_audio_base64 和 response_text 可能为 None
        """
        write_chat_debug("=" * 50)
        write_chat_debug("chat() 函数被调用")

        if not self.client:
            write_chat_debug("ERROR: OpenAI 客户端未初始化")
            return None, None, "OpenAI 客户端未初始化，请检查 API Key 配置"

        if not self.audio_processor.validate_audio_data(audio_base64):
            write_chat_debug("ERROR: 无效的音频数据")
            return None, None, "无效的音频数据"

        # 调试：记录输入音频
        write_chat_debug(f"输入音频 base64 长度: {len(audio_base64)} 字符")
        write_chat_debug(f"配置 convert_audio_backend: {self.config.convert_audio_backend}")

        try:
            messages = self._prepare_messages(audio_base64, system_prompt)

            write_chat_debug("调用 OpenAI API (stream=True)...")

            # gpt-audio-mini 要求音频输出时必须使用 stream=True
            # 注意：stream=True 时音频格式必须是 "pcm16"
            stream = self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                modalities=["text", "audio"],
                audio={"voice": "alloy", "format": "pcm16"},
                stream=True
            )

            # 处理流式响应
            # 注意：delta.audio 是 dict 类型，不是对象
            response_audio_chunks = []  # 收集所有音频 chunk
            response_text_parts = []    # 收集所有文本 chunk

            for chunk in stream:
                if chunk.choices:
                    choice = chunk.choices[0]

                    # 获取 delta
                    delta = getattr(choice, 'delta', None)
                    if delta is not None:
                        # 检查 audio 字段（dict 类型）
                        audio = getattr(delta, 'audio', None)
                        if audio and isinstance(audio, dict):
                            # transcript 字段包含文本
                            if 'transcript' in audio:
                                response_text_parts.append(audio['transcript'])
                            # data 字段包含 base64 编码的音频数据
                            # 只添加非空的数据，避免空字符串问题
                            if 'data' in audio and audio['data']:
                                response_audio_chunks.append(audio['data'])

            # 合并所有音频 chunk（按顺序连接）
            response_audio = ''.join(response_audio_chunks) if response_audio_chunks else None
            # 合并所有文本 chunk（按顺序连接）
            response_text = ''.join(response_text_parts) if response_text_parts else ""

            # 调试：记录 API 响应
            write_chat_debug(f"收到音频块数: {len(response_audio_chunks)}")
            if response_audio:
                write_chat_debug(f"合并后音频 base64 长度: {len(response_audio)} 字符")

            # 如果没有获取到文字，尝试从完整响应获取
            if not response_text and not response_audio:
                write_chat_debug("ERROR: API 未返回有效响应")
                return None, None, "API 未返回有效响应"

            # 如果配置了后端转换，将 PCM16 转换为 WAV
            write_chat_debug(f"检查转换条件: response_audio={response_audio is not None}, convert_audio_backend={self.config.convert_audio_backend}")
            if response_audio and self.config.convert_audio_backend:
                write_chat_debug("开始 PCM16 -> WAV 转换...")
                try:
                    wav_audio = self.audio_processor.pcm16_to_wav(response_audio)
                    write_chat_debug(f"转换成功！WAV base64 长度: {len(wav_audio)} 字符")
                    response_audio = wav_audio
                except PCM16ConversionError as e:
                    # 转换失败时返回错误给前端
                    error_msg = f"音频转换失败: {str(e)}"
                    write_chat_debug(f"ERROR: {error_msg}")
                    return None, None, error_msg
            else:
                if response_audio:
                    write_chat_debug(f"WARNING: 跳过后端转换（convert_audio_backend={self.config.convert_audio_backend}）")
                else:
                    write_chat_debug("WARNING: response_audio 为 None，跳过转换")

            # 保存到历史记录（使用简单字符串格式，避免无效的音频占位符）
            self.conversation_history.append({
                "role": "user",
                "content": "（用户发送了音频）"
            })

            if response_text or response_audio:
                self.conversation_history.append({
                    "role": "assistant",
                    "content": response_text or "（语音回复）"
                })

            write_chat_debug(f"最终返回 audio={response_audio is not None}, text={response_text is not None}")
            write_chat_debug("=" * 50)
            return response_audio, response_text if response_text else None, None

        except Exception as e:
            error_msg = f"API 请求失败: {str(e)}"
            write_chat_debug(f"EXCEPTION: {error_msg}")
            return None, None, error_msg

    def clear_history(self) -> None:
        """清空对话历史"""
        self.conversation_history = []

    def get_history(self) -> List[Dict]:
        """获取对话历史"""
        return self.conversation_history.copy()

    def set_history(self, history: List[Dict]) -> None:
        """设置对话历史"""
        self.conversation_history = history.copy()

    def get_history_summary(self) -> List[Dict]:
        """
        获取简化的对话历史（用于前端显示）

        Returns:
            简化的历史记录列表
        """
        summary = []

        for msg in self.conversation_history:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            # 处理复杂的内容结构
            if isinstance(content, list):
                text_parts = [c.get("text", "") for c in content if c.get("type") == "text"]
                text = " ".join(text_parts) if text_parts else "（音频消息）"
            else:
                text = content

            summary.append({
                "role": role,
                "content": text
            })

        return summary


# 全局聊天管理器实例
_chat_manager: Optional[ChatManager] = None


def get_chat_manager() -> ChatManager:
    """
    获取全局聊天管理器实例（单例模式）

    Returns:
        ChatManager 实例
    """
    global _chat_manager
    if _chat_manager is None:
        _chat_manager = ChatManager()
    return _chat_manager


def reset_chat_manager() -> None:
    """重置全局聊天管理器实例"""
    global _chat_manager
    _chat_manager = None
