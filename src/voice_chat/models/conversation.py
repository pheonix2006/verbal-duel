"""会话相关模型"""

from typing import Optional, List
from pydantic import BaseModel


class ConversationCreate(BaseModel):
    """创建会话请求模型"""
    title: Optional[str] = None
    system_prompt: Optional[str] = None


class ConversationUpdate(BaseModel):
    """更新会话请求模型"""
    title: str


class ConversationResponse(BaseModel):
    """会话响应模型"""
    id: str
    title: Optional[str] = None
    system_prompt: Optional[str] = None
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    """消息响应模型"""
    id: str
    conversation_id: str
    role: str
    content: Optional[str] = None
    audio_path: Optional[str] = None
    created_at: str


class ConversationDetail(BaseModel):
    """会话详情响应模型"""
    conversation: ConversationResponse
    messages: List[MessageResponse]
