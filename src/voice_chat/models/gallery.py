"""图鉴相关模型"""

from typing import Optional, List
from pydantic import BaseModel


class PhraseRequest(BaseModel):
    """词汇请求模型"""
    phrase: str
    meaning: str
    example: str
    context: str
    difficulty: str = "intermediate"
    tags: List[str] = []
    source_scenario: str = ""
    source_scenario_title: str = ""


class PhraseUpdateRequest(BaseModel):
    """词汇更新请求模型"""
    phrase: Optional[str] = None
    meaning: Optional[str] = None
    example: Optional[str] = None
    context: Optional[str] = None
    difficulty: Optional[str] = None
    tags: Optional[List[str]] = None
    mastered: Optional[bool] = None
