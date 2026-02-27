"""
聊天核心逻辑模块
处理与 OpenRouter API 的通信
"""

import base64
import logging
import os
from typing import List, Dict, Optional, Tuple
from openai import OpenAI

from ..core.config import get_config
from ..core import database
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
        # 当前会话 ID
        self.current_conversation_id: Optional[str] = None
        # 会话缓存（用于 API 消息格式）
        self._conversation_cache: Dict[str, List[Dict]] = {}
        # 转录服务（懒加载）
        self._transcription_service: Optional["TranscriptionService"] = None

    @property
    def transcription_service(self) -> "TranscriptionService":
        """懒加载转录服务"""
        if self._transcription_service is None and self.client:
            from .transcription import TranscriptionService
            self._transcription_service = TranscriptionService(self.client)
        return self._transcription_service

    @property
    def conversation_history(self) -> List[Dict]:
        """
        获取当前会话的对话历史（兼容属性）

        Returns:
            当前会话的消息列表
        """
        return self.get_history()

    @conversation_history.setter
    def conversation_history(self, history: List[Dict]) -> None:
        """
        设置当前会话的对话历史（兼容属性）

        Args:
            history: 消息列表
        """
        # 确保有当前会话
        if not self.current_conversation_id:
            self._ensure_current_conversation()

        if self.current_conversation_id:
            self._conversation_cache[self.current_conversation_id] = history.copy()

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

    def _ensure_current_conversation(self, system_prompt: Optional[str] = None) -> str:
        """
        确保有当前会话，如果没有则创建一个

        Args:
            system_prompt: 可选的系统提示词

        Returns:
            当前会话 ID
        """
        if self.current_conversation_id is None:
            # 创建新会话
            conversation = database.create_conversation(
                title="新对话",
                system_prompt=system_prompt
            )
            self.current_conversation_id = conversation.id
            self._conversation_cache[conversation.id] = []
        return self.current_conversation_id

    def set_current_conversation(self, conversation_id: str) -> bool:
        """
        设置当前会话

        Args:
            conversation_id: 会话 ID

        Returns:
            是否设置成功
        """
        # 验证会话是否存在
        conversation = database.get_conversation(conversation_id)
        if conversation is None:
            return False

        self.current_conversation_id = conversation_id

        # 如果缓存中没有，从数据库加载
        if conversation_id not in self._conversation_cache:
            messages = database.get_messages_by_conversation(conversation_id)
            self._conversation_cache[conversation_id] = [
                {"role": msg.role, "content": msg.content or ""}
                for msg in messages
            ]

        return True

    def get_current_conversation_id(self) -> Optional[str]:
        """
        获取当前会话 ID

        Returns:
            当前会话 ID，如果没有则返回 None
        """
        return self.current_conversation_id

    def _prepare_messages(
        self,
        audio_base64: str,
        system_prompt: Optional[str] = None,
        conversation_id: Optional[str] = None,
        audio_format: str = "wav"
    ) -> tuple[List[Dict], str]:
        """
        准备 API 请求的消息列表

        Args:
            audio_base64: WAV 格式的 base64 编码音频
            system_prompt: 系统提示词
            conversation_id: 会话 ID（可选）
            audio_format: 音频格式（默认 wav）

        Returns:
            (消息列表, 会话 ID)
        """
        # 确保有当前会话
        if conversation_id:
            # 验证会话是否存在
            conversation = database.get_conversation(conversation_id)
            if conversation:
                self.current_conversation_id = conversation_id
            else:
                # 会话不存在，创建新的
                conv = database.create_conversation(system_prompt=system_prompt)
                self.current_conversation_id = conv.id
        else:
            self._ensure_current_conversation(system_prompt)

        messages = []

        # 添加系统提示词（优先使用会话的提示词）
        conv = database.get_conversation(self.current_conversation_id)
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        elif conv and conv.system_prompt:
            messages.append({
                "role": "system",
                "content": conv.system_prompt
            })
        else:
            messages.append({
                "role": "system",
                "content": self.config.default_system_prompt
            })

        # 添加历史消息（从缓存）
        history = self._conversation_cache.get(self.current_conversation_id, [])
        messages.extend(history)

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
                        "format": audio_format
                    }
                }
            ]
        })

        return messages, self.current_conversation_id

    def chat(
        self,
        audio_base64: str,
        system_prompt: Optional[str] = None,
        conversation_id: Optional[str] = None,
        save_audio: bool = False,
        audio_format: str = "webm"
    ) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str], Optional[str]]:
        """
        发送聊天请求

        Args:
            audio_base64: base64 编码的音频数据
            system_prompt: 系统提示词（可选）
            conversation_id: 会话 ID（可选）
            save_audio: 是否保存音频文件
            audio_format: 音频格式（默认 webm）

        Returns:
            (response_audio_base64, response_text, error_message, conversation_id, user_transcript)
            如果成功，error_message 为 None
            如果失败，response_audio_base64 和 response_text 可能为 None
            user_transcript: 用户音频的转录文字，失败时为 None
        """
        write_chat_debug("=" * 50)
        write_chat_debug("chat() 函数被调用")

        if not self.client:
            write_chat_debug("ERROR: OpenAI 客户端未初始化")
            return None, None, "OpenAI 客户端未初始化，请检查 API Key 配置", None, None

        if not self.audio_processor.validate_audio_data(audio_base64):
            write_chat_debug("ERROR: 无效的音频数据")
            return None, None, "无效的音频数据", None, None

        # 调试：记录输入音频
        write_chat_debug(f"输入音频 base64 长度: {len(audio_base64)} 字符")
        write_chat_debug(f"配置 convert_audio_backend: {self.config.convert_audio_backend}")

        # 用户音频文件路径
        user_audio_path: Optional[str] = None
        assistant_audio_path: Optional[str] = None

        # 用户转录文字（用于保存消息）
        user_transcript: Optional[str] = None

        try:
            # 尝试转录用户音频（优雅降级）
            try:
                ts = self.transcription_service
                write_chat_debug(f"转录服务状态: {'可用' if ts else '不可用'}")
                write_chat_debug(f"转录音频格式: {audio_format}")
                if ts:
                    user_transcript = ts.transcribe(audio_base64, audio_format)
                    if user_transcript:
                        write_chat_debug(f"用户音频转录成功: {user_transcript[:50]}...")
                    else:
                        write_chat_debug("用户音频转录失败或返回空")
            except Exception as e:
                write_chat_debug(f"转录服务异常: {type(e).__name__}: {e}")
                user_transcript = None

            messages, conv_id = self._prepare_messages(audio_base64, system_prompt, conversation_id, audio_format)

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
                return None, None, "API 未返回有效响应", conv_id, user_transcript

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
                    return None, None, error_msg, conv_id, user_transcript
            else:
                if response_audio:
                    write_chat_debug(f"WARNING: 跳过后端转换（convert_audio_backend={self.config.convert_audio_backend}）")
                else:
                    write_chat_debug("WARNING: response_audio 为 None，跳过转换")

            # 保存消息到数据库
            if save_audio:
                # 保存用户音频文件
                user_audio_path = self._save_audio_file(conv_id, None, audio_base64, "user")
                # 保存助手音频文件
                if response_audio:
                    assistant_audio_path = self._save_audio_file(conv_id, None, response_audio, "assistant")

            # 使用转录文字（如果有）代替默认文本
            user_content = user_transcript or "（用户发送了音频）"

            # 保存用户消息到数据库
            user_msg_id = str(database.create_message(
                conversation_id=conv_id,
                role="user",
                content=user_content,
                audio_path=user_audio_path
            ).id)

            # 保存助手消息到数据库
            assistant_content = response_text or "（语音回复）"
            assistant_msg_id = str(database.create_message(
                conversation_id=conv_id,
                role="assistant",
                content=assistant_content,
                audio_path=assistant_audio_path
            ).id)

            # 更新缓存
            if conv_id not in self._conversation_cache:
                self._conversation_cache[conv_id] = []
            self._conversation_cache[conv_id].extend([
                {"role": "user", "content": user_content},
                {"role": "assistant", "content": assistant_content}
            ])

            write_chat_debug(f"最终返回 audio={response_audio is not None}, text={response_text is not None}")
            write_chat_debug("=" * 50)
            return response_audio, response_text if response_text else None, None, conv_id, user_transcript

        except Exception as e:
            error_msg = f"API 请求失败: {str(e)}"
            write_chat_debug(f"EXCEPTION: {error_msg}")
            return None, None, error_msg, self.current_conversation_id, user_transcript

    def _save_audio_file(self, conversation_id: str, message_id: Optional[str], audio_base64: str, role: str) -> str:
        """
        保存音频文件到磁盘

        Args:
            conversation_id: 会话 ID
            message_id: 消息 ID（可选）
            audio_base64: base64 编码的音频数据
            role: 角色（user 或 assistant）

        Returns:
            音频文件相对路径
        """
        import base64

        # 创建会话目录
        conv_dir = os.path.join(database.get_audio_dir(), conversation_id)
        os.makedirs(conv_dir, exist_ok=True)

        # 生成文件名
        if message_id:
            filename = f"{message_id}.wav"
        else:
            # 使用时间戳
            import time
            filename = f"{int(time.time() * 1000)}_{role}.wav"

        file_path = os.path.join(conv_dir, filename)

        # 解码并保存
        audio_data = base64.b64decode(audio_base64)
        with open(file_path, "wb") as f:
            f.write(audio_data)

        # 返回相对路径
        return f"data/audio/{conversation_id}/{filename}"

    def clear_history(self) -> None:
        """清空当前会话的对话历史"""
        if self.current_conversation_id:
            database.delete_messages_by_conversation(self.current_conversation_id)
            if self.current_conversation_id in self._conversation_cache:
                self._conversation_cache[self.current_conversation_id] = []

    def get_history(self) -> List[Dict]:
        """获取当前会话的对话历史（返回副本，修改不影响原数据）"""
        if not self.current_conversation_id:
            return []
        history = self.get_conversation_messages_with_audio(self.current_conversation_id)
        return [msg.copy() for msg in history]  # 返回深拷贝

    def set_history(self, history: List[Dict]) -> None:
        """设置当前会话的对话历史（不推荐使用，仅用于兼容）"""
        # 确保有当前会话
        if not self.current_conversation_id:
            self._ensure_current_conversation()

        if self.current_conversation_id:
            self._conversation_cache[self.current_conversation_id] = history.copy()

    def get_history_summary(self, conversation_id: Optional[str] = None) -> List[Dict]:
        """
        获取简化的对话历史（用于前端显示）

        Args:
            conversation_id: 会话 ID（可选，不指定则使用当前会话）

        Returns:
            简化的历史记录列表
        """
        # 确定要查询的会话
        conv_id = conversation_id or self.current_conversation_id

        if not conv_id:
            return []

        # 先尝试从数据库获取消息
        messages = database.get_messages_by_conversation(conv_id)

        # 如果数据库没有消息，尝试从缓存获取
        if not messages and conv_id in self._conversation_cache:
            cache = self._conversation_cache[conv_id]
            summary = []
            for i, msg in enumerate(cache):
                content = msg.get("content", "")
                # 解析复杂内容格式
                if isinstance(content, list):
                    # 从内容列表中提取文本
                    text_parts = []
                    has_audio = False
                    for item in content:
                        if isinstance(item, dict):
                            if item.get("type") == "text" and item.get("text"):
                                text_parts.append(item["text"])
                            elif item.get("type") == "input_audio":
                                has_audio = True
                    if text_parts:
                        content = " ".join(text_parts)
                    elif has_audio:
                        content = "（音频消息）"
                    else:
                        content = ""
                summary.append({
                    "id": str(i),
                    "role": msg.get("role", "user"),
                    "content": content,
                    "audio_path": None
                })
            return summary

        summary = []
        for msg in messages:
            summary.append({
                "id": msg.id,
                "role": msg.role,
                "content": msg.content or "",
                "audio_path": msg.audio_path
            })

        return summary

    def get_conversation_messages_with_audio(self, conversation_id: Optional[str] = None) -> List[Dict]:
        """
        获取会话消息（包含用于 API 的格式）

        Args:
            conversation_id: 会话 ID（可选，不指定则使用当前会话）

        Returns:
            消息列表（API 格式）
        """
        conv_id = conversation_id or self.current_conversation_id

        if not conv_id:
            return []

        # 使用缓存
        if conv_id in self._conversation_cache:
            return self._conversation_cache[conv_id]

        # 从数据库加载
        messages = database.get_messages_by_conversation(conv_id)
        api_messages = [
            {"role": msg.role, "content": msg.content or ""}
            for msg in messages
        ]
        self._conversation_cache[conv_id] = api_messages

        return api_messages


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
