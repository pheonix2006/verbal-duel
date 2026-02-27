"""报告相关模型"""

from typing import Optional, List, Dict
from pydantic import BaseModel


class ReportGenerateRequest(BaseModel):
    """报告生成请求模型"""
    conversation_id: str
    scenario_id: Optional[str] = None
    scenario_title: Optional[str] = None


class ReportResponse(BaseModel):
    """报告响应模型"""
    conversation_id: str
    scenario_title: str
    created_at: str
    duration_seconds: int
    total_turns: int
    overall_score: float
    xp_gained: int
    primary_goal_achieved: bool = False
    secondary_goals_progress: Dict = {}
    highlights: List[Dict] = []
    improvements: List[Dict] = []
    ghost_dialogs: List[Dict] = []
    score_breakdown: Dict = {}
