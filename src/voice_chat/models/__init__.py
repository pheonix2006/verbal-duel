"""Pydantic 模型"""

from .chat import (
    ChatRequest, ChatResponse, HistoryItem, ExportData
)
from .conversation import (
    ConversationCreate, ConversationUpdate,
    ConversationResponse, MessageResponse, ConversationDetail
)
from .scenario import (
    ScenarioGenerateRequest, ScenarioChatRequest, ScenarioSaveRequest
)
from .luna import (
    LunaFeedbackRequest, NotebookEntryRequest
)
from .gallery import (
    PhraseRequest, PhraseUpdateRequest
)
from .shadow import (
    ShadowAnalysisRequest, ShadowAnalysisResponse,
    ShadowFeedbackRequest, ShadowFeedbackResponse,
    HUDPositiveFeedback, HUDCorrection, HUDFeedback
)
from .report import (
    ReportGenerateRequest, ReportResponse
)

__all__ = [
    # Chat
    "ChatRequest", "ChatResponse", "HistoryItem", "ExportData",
    # Conversation
    "ConversationCreate", "ConversationUpdate",
    "ConversationResponse", "MessageResponse", "ConversationDetail",
    # Scenario
    "ScenarioGenerateRequest", "ScenarioChatRequest", "ScenarioSaveRequest",
    # Luna
    "LunaFeedbackRequest", "NotebookEntryRequest",
    # Gallery
    "PhraseRequest", "PhraseUpdateRequest",
    # Shadow
    "ShadowAnalysisRequest", "ShadowAnalysisResponse",
    "ShadowFeedbackRequest", "ShadowFeedbackResponse",
    "HUDPositiveFeedback", "HUDCorrection", "HUDFeedback",
    # Report
    "ReportGenerateRequest", "ReportResponse",
]
