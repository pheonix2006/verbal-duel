"""场景相关模型"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ScenarioGenerateRequest(BaseModel):
    """场景生成请求"""
    preference: str = ""
    difficulty: str = "intermediate"
    scenario_type: str = "daily"


class ScenarioChatRequest(BaseModel):
    """场景对话请求"""
    audio_base64: str
    scenario_id: str
    system_prompt: Optional[str] = None
    audio_format: str = "webm"


class ScenarioSaveRequest(BaseModel):
    """场景保存请求模型"""
    model_config = {"extra": "allow"}  # 允许额外字段

    # 必填字段
    scenario_id: str
    title: str
    setting: str
    npc_name: str
    npc_role: str

    # 可选字段（有默认值）
    atmosphere: str = ""
    npc_personality: str = ""
    npc_hidden_motive: str = ""
    npc_speech_style: str = ""
    npc_opening_line: str = ""
    player_role: str = ""
    player_background: str = ""
    player_constraints: List[str] = []
    primary_goal: str = ""
    primary_success_criteria: str = ""
    secondary_goals: Any = None
    hidden_goal: Optional[dict] = None
    vocab_booster: Any = None
    luna_briefing: str = ""
    luna_tips: List[str] = []
    cultural_notes: List[str] = []
    difficulty_tier: str = "intermediate"
    tags: List[str] = []
    version: str = "1.0.0"
    created_at: str = ""
    user_rating: Optional[float] = None
    play_count: int = 0
