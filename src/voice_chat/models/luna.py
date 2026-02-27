"""Luna 相关模型"""

from typing import Optional, List
from pydantic import BaseModel


class LunaFeedbackRequest(BaseModel):
    """Luna 反馈请求模型"""
    question: str
    conversation_context: Optional[str] = None


class NotebookEntryRequest(BaseModel):
    """黑话本条目请求模型"""
    phrase: str
    meaning: str
    context: str
    tags: List[str] = []
