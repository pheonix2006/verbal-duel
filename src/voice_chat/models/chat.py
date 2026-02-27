"""聊天相关模型"""

from typing import Optional, List
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """聊天请求模型"""
    audio: str = Field(..., description="base64 编码的音频")
    format: str = Field(default="webm", description="音频格式")
    system_prompt: Optional[str] = Field(None, description="可选的系统提示词")
    conversation_id: Optional[str] = Field(None, description="可选的会话 ID")


class ChatResponse(BaseModel):
    """聊天响应模型"""
    audio: Optional[str] = Field(None, description="base64 编码的响应音频")
    text: Optional[str] = Field(None, description="响应文字")
    user_transcript: Optional[str] = Field(None, description="用户音频的转录文字")
    format: str = Field(default="wav", description="音频格式")
    error: Optional[str] = Field(None, description="错误信息")
    shadow_evaluation: Optional[dict] = Field(None, description="Shadow Evaluator 评估结果")


class HistoryItem(BaseModel):
    """历史记录项模型"""
    role: str = Field(..., description="角色: 'user' 或 'assistant'")
    content: str = Field(..., description="对话内容")


class ExportData(BaseModel):
    """导出数据模型"""
    conversations: List[HistoryItem] = Field(..., description="对话列表")
    export_time: str = Field(..., description="导出时间")
    model: str = Field(..., description="使用的模型")
    total_messages: int = Field(..., description="总消息数")
