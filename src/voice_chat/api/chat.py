"""聊天 API 路由"""

from datetime import datetime
from fastapi import APIRouter

from ..models import ChatRequest, ChatResponse, HistoryItem, ExportData
from ..services import get_chat_manager, get_audio_processor
from ..core import get_config

router = APIRouter()

# 调试日志文件路径
DEBUG_LOG = "E:\\Project\\English\\direct_debug.log"


def write_debug(msg):
    """直接写入调试日志到文件"""
    with open(DEBUG_LOG, "a", encoding="utf-8") as f:
        f.write(f"{msg}\n")
    print(f"[DIRECT DEBUG] {msg}")  # 同时打印到控制台


@router.post("/chat")
async def chat(request: ChatRequest):
    """
    聊天接口

    接收用户音频，返回 AI 的语音和文字回复
    """
    write_debug("=" * 50)
    write_debug("CHAT 端点被调用")

    chat_manager = get_chat_manager()
    audio_processor = get_audio_processor()

    # 调试日志（使用 logger）
    write_debug(f"[DEBUG /chat] 输入格式: {request.format}")
    write_debug(f"[DEBUG /chat] 输入音频 base64 长度: {len(request.audio)} 字符")

    # 验证音频数据
    if not audio_processor.validate_audio_data(request.audio):
        write_debug("[DEBUG /chat] 音频验证失败")
        return ChatResponse(
            error="无效的音频数据"
        )

    # 转换音频格式 (webm -> wav)
    write_debug(f"[DEBUG /chat] 开始音频转换 {request.format} -> wav")
    wav_base64 = audio_processor.process_input_audio(
        request.audio,
        request.format
    )

    if not wav_base64:
        write_debug("[DEBUG /chat] 音频转换失败")
        return ChatResponse(
            error="音频格式转换失败，请确保已安装 ffmpeg"
        )

    write_debug(f"[DEBUG /chat] 转换成功，WAV base64 长度: {len(wav_base64)} 字符")

    # 调用聊天 API
    # 注意：音频已转换为 WAV 格式，所以 audio_format 必须是 "wav"
    write_debug("[DEBUG /chat] 调用 chat_manager.chat...")
    response_audio, response_text, error, conversation_id, user_transcript = chat_manager.chat(
        wav_base64,
        request.system_prompt,
        request.conversation_id,
        save_audio=True,  # 启用音频文件保存
        audio_format="wav"  # 传入转换后的格式
    )

    if error:
        write_debug(f"[DEBUG /chat] chat_manager.chat 返回错误: {error}")
        return ChatResponse(error=error)

    write_debug(f"[DEBUG /chat] 返回响应, conversation_id={conversation_id}")
    if response_audio:
        write_debug(f"[DEBUG /chat] 响应音频 base64 长度: {len(response_audio)} 字符")
    else:
        write_debug("[DEBUG /chat] 响应音频为 None")

    write_debug("=" * 50)

    return ChatResponse(
        audio=response_audio,
        text=response_text,
        user_transcript=user_transcript,
        format="wav"
    )


@router.get("/history", response_model=list[HistoryItem])
async def get_history(conversation_id: str = None):
    """
    获取对话历史

    返回指定会话的所有对话记录
    """
    chat_manager = get_chat_manager()
    history = chat_manager.get_history_summary(conversation_id)

    return [
        HistoryItem(role=item["role"], content=item["content"])
        for item in history
    ]


@router.post("/clear")
async def clear_history():
    """
    清空对话历史

    清除当前会话的所有对话记录
    """
    chat_manager = get_chat_manager()
    chat_manager.clear_history()

    return {
        "status": "success",
        "message": "对话历史已清空"
    }


@router.get("/export", response_model=ExportData)
async def export_history():
    """
    导出对话历史

    以 JSON 格式导出完整的对话记录
    """
    chat_manager = get_chat_manager()
    config = get_config()

    history = chat_manager.get_history_summary()

    return ExportData(
        conversations=[
            HistoryItem(role=item["role"], content=item["content"])
            for item in history
        ],
        export_time=datetime.now().isoformat(),
        model=config.model,
        total_messages=len(history)
    )
