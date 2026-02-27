"""Shadow Evaluator 相关模型"""

from typing import Optional, List, Dict
from pydantic import BaseModel


class ShadowAnalysisRequest(BaseModel):
    """Shadow Evaluator 分析请求模型"""
    user_audio: Optional[str] = None  # base64 编码的音频（可选）
    user_transcript: str  # 用户文字转录
    npc_response: str  # NPC 响应
    scenario_id: str  # 场景 ID
    conversation_history: List[dict] = []  # 对话历史（可选）


class ShadowObjectiveResponse(BaseModel):
    """目标状态响应"""
    primary: Optional[dict] = None
    secondary: Optional[dict] = None
    hidden: Optional[dict] = None


class ShadowAnalysisResponse(BaseModel):
    """Shadow Evaluator 分析响应模型"""
    objectives: dict  # 目标进度
    quality_metrics: dict  # 质量指标
    feedback_hints: List[str]  # 反馈提示
    xp_gained: int  # 获得经验


class HUDPositiveFeedback(BaseModel):
    """HUD 正向反馈（地道表达、优秀表现等）"""
    type: str  # "native_expression", "goal_progress", "excellent_pronunciation"
    message: str  # 显示给用户的消息
    details: Optional[dict] = None  # 额外详情
    xp_bonus: int = 0  # 经验奖励


class HUDCorrection(BaseModel):
    """HUD 纠正提示（语法错误、更好的表达方式）"""
    type: str  # "grammar", "vocabulary", "pronunciation"
    original: str  # 原始表达
    suggestion: str  # 建议表达
    explanation: Optional[str] = None  # 解释说明


class HUDFeedback(BaseModel):
    """HUD 反馈集合"""
    positive_feedback: List[HUDPositiveFeedback] = []
    corrections: List[HUDCorrection] = []
    cheat_sheet_updates: List[str] = []  # Cheat Sheet 静默更新
    xp_gained: int = 0


class ShadowFeedbackRequest(BaseModel):
    """Shadow Evaluator 实时反馈请求"""
    scenario_id: str
    user_transcript: str
    npc_response: str
    session_context: Optional[dict] = None  # 会话上下文（如轮次、历史等）


class ShadowFeedbackResponse(BaseModel):
    """Shadow Evaluator 实时反馈响应"""
    hud_feedback: HUDFeedback
    objectives_progress: dict = {}  # 目标进度（给前端显示进度条）
