"""
Services 层 - 业务逻辑模块

包含所有核心服务：
- audio: 音频处理服务
- transcription: 转录服务
- chat: 聊天管理服务
- scenario: 场景管理服务
- luna: Luna 助手服务
- shadow_evaluator: Shadow Evaluator 评估服务
- gallery: 图鉴/收藏管理服务
- report_generator: 报告生成服务
"""

from .audio import (
    AudioProcessor,
    get_audio_processor,
    reset_audio_processor,
    PCM16ConversionError,
)

from .transcription import TranscriptionService

from .chat import (
    ChatManager,
    get_chat_manager,
    reset_chat_manager,
)

from .scenario import (
    Scenario,
    ScenarioManager,
    ScenarioGenerator,
    get_scenario_manager,
    normalize_secondary_goals,
)

from .luna import (
    NotebookEntry,
    UserMistake,
    UserState,
    LunaManager,
    get_luna_manager,
    reset_luna_manager,
)

from .shadow_evaluator import (
    AudioFeatures,
    TextAnalysis,
    ObjectiveStatus,
    AudioAnalyzer,
    TextAnalyzer,
    ObjectiveTracker,
    ShadowEvaluator,
    get_shadow_evaluator,
    reset_shadow_evaluator,
)

from .gallery import (
    PhraseEntry,
    CollectionManager,
    get_collection_manager,
    reset_collection_manager,
)

from .report_generator import (
    HighlightMoment,
    ImprovementArea,
    GhostDialog,
    ReportTemplate,
    ConversationHighlighter,
    ImprovementMapper,
    GhostDialogGenerator,
    ReportGenerator,
    get_report_generator,
    reset_report_generator,
)

__all__ = [
    # Audio
    "AudioProcessor",
    "get_audio_processor",
    "reset_audio_processor",
    "PCM16ConversionError",
    # Transcription
    "TranscriptionService",
    # Chat
    "ChatManager",
    "get_chat_manager",
    "reset_chat_manager",
    # Scenario
    "Scenario",
    "ScenarioManager",
    "ScenarioGenerator",
    "get_scenario_manager",
    "normalize_secondary_goals",
    # Luna
    "NotebookEntry",
    "UserMistake",
    "UserState",
    "LunaManager",
    "get_luna_manager",
    "reset_luna_manager",
    # Shadow Evaluator
    "AudioFeatures",
    "TextAnalysis",
    "ObjectiveStatus",
    "AudioAnalyzer",
    "TextAnalyzer",
    "ObjectiveTracker",
    "ShadowEvaluator",
    "get_shadow_evaluator",
    "reset_shadow_evaluator",
    # Gallery
    "PhraseEntry",
    "CollectionManager",
    "get_collection_manager",
    "reset_collection_manager",
    # Report Generator
    "HighlightMoment",
    "ImprovementArea",
    "GhostDialog",
    "ReportTemplate",
    "ConversationHighlighter",
    "ImprovementMapper",
    "GhostDialogGenerator",
    "ReportGenerator",
    "get_report_generator",
    "reset_report_generator",
]
