"""会话管理 API 路由"""

import os
import re
import base64
from fastapi import APIRouter, HTTPException

from ..models import (
    ConversationCreate, ConversationUpdate,
    ConversationResponse, MessageResponse, ConversationDetail
)
from ..services import get_chat_manager
from ..core import (
    create_conversation, get_conversation, update_conversation,
    delete_conversation, get_all_conversations, get_messages_by_conversation,
    get_audio_dir
)

router = APIRouter()


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation_endpoint(request: ConversationCreate):
    """
    创建新会话

    创建一个新的对话会话
    """
    conversation = create_conversation(
        title=request.title,
        system_prompt=request.system_prompt
    )

    # 设置为当前会话
    chat_manager = get_chat_manager()
    chat_manager.set_current_conversation(conversation.id)

    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        system_prompt=conversation.system_prompt,
        created_at=conversation.created_at.isoformat() if conversation.created_at else "",
        updated_at=conversation.updated_at.isoformat() if conversation.updated_at else ""
    )


@router.get("/conversations", response_model=list[ConversationResponse])
async def get_conversations():
    """
    获取所有会话列表

    返回所有会话，按更新时间倒序排列
    """
    conversations = get_all_conversations()

    return [
        ConversationResponse(
            id=conv.id,
            title=conv.title,
            system_prompt=conv.system_prompt,
            created_at=conv.created_at.isoformat() if conv.created_at else "",
            updated_at=conv.updated_at.isoformat() if conv.updated_at else ""
        )
        for conv in conversations
    ]


@router.get("/conversations/current")
async def get_current_conversation_endpoint():
    """
    获取当前会话 ID

    返回当前活动的会话 ID
    """
    chat_manager = get_chat_manager()
    current_id = chat_manager.get_current_conversation_id()

    if current_id is None:
        return {
            "conversation_id": None,
            "message": "没有当前会话"
        }

    # 获取会话详情
    conversation = get_conversation(current_id)
    if not conversation:
        # 会话不存在，清空当前会话
        chat_manager.set_current_conversation(None)
        return {
            "conversation_id": None,
            "message": "当前会话不存在"
        }

    return {
        "conversation_id": current_id,
        "conversation": {
            "id": conversation.id,
            "title": conversation.title,
            "system_prompt": conversation.system_prompt
        }
    }


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation_detail(conversation_id: str):
    """
    获取指定会话详情

    返回会话信息和消息列表
    """
    conversation = get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")

    messages = get_messages_by_conversation(conversation_id)

    return ConversationDetail(
        conversation=ConversationResponse(
            id=conversation.id,
            title=conversation.title,
            system_prompt=conversation.system_prompt,
            created_at=conversation.created_at.isoformat() if conversation.created_at else "",
            updated_at=conversation.updated_at.isoformat() if conversation.updated_at else ""
        ),
        messages=[
            MessageResponse(
                id=msg.id,
                conversation_id=msg.conversation_id,
                role=msg.role,
                content=msg.content,
                audio_path=msg.audio_path,
                created_at=msg.created_at.isoformat() if msg.created_at else ""
            )
            for msg in messages
        ]
    )


@router.put("/conversations/{conversation_id}", response_model=ConversationResponse)
async def update_conversation_title(conversation_id: str, request: ConversationUpdate):
    """
    更新会话标题

    更新指定会话的标题
    """
    conversation = update_conversation(
        conversation_id=conversation_id,
        title=request.title
    )

    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")

    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        system_prompt=conversation.system_prompt,
        created_at=conversation.created_at.isoformat() if conversation.created_at else "",
        updated_at=conversation.updated_at.isoformat() if conversation.updated_at else ""
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation_endpoint(conversation_id: str):
    """
    删除会话

    删除指定会话及其关联的消息和音频文件
    """
    # 删除会话（级联删除消息和音频文件）
    success = delete_conversation(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 如果删除的是当前会话，清空当前会话 ID
    chat_manager = get_chat_manager()
    if chat_manager.get_current_conversation_id() == conversation_id:
        chat_manager.set_current_conversation(None)

    return {
        "status": "success",
        "message": "会话已删除"
    }


@router.get("/audio/{conversation_id}/{filename}")
async def get_audio_file(conversation_id: str, filename: str):
    """
    获取指定会话的音频文件

    返回音频文件的 base64 编码内容
    """
    # 安全检查：确保 conversation_id 是有效的 UUID 格式
    if not re.match(r'^[a-f0-9-]{36}$', conversation_id):
        raise HTTPException(status_code=400, detail="无效的会话 ID")

    # 安全检查：确保文件名合法（防止路径遍历攻击）
    if not re.match(r'^[\w_\-\.]+\.wav$', filename):
        raise HTTPException(status_code=400, detail="无效的文件名")

    audio_dir = get_audio_dir()
    file_path = os.path.join(audio_dir, conversation_id, filename)

    # 检查文件是否存在
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="音频文件不存在")

    # 读取文件并转换为 base64
    with open(file_path, 'rb') as f:
        audio_data = f.read()

    base64_data = base64.b64encode(audio_data).decode('utf-8')

    return {"audio": base64_data}


@router.post("/conversations/{conversation_id}/switch")
async def switch_conversation(conversation_id: str):
    """
    切换当前会话

    切换后，/chat 请求将关联到该会话
    """
    chat_manager = get_chat_manager()
    success = chat_manager.set_current_conversation(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {
        "status": "success",
        "message": "已切换到指定会话",
        "conversation_id": conversation_id
    }
