"""自定义异常"""


class VoiceChatError(Exception):
    """基础异常类"""
    pass


class ConfigError(VoiceChatError):
    """配置错误"""
    pass


class AudioConversionError(VoiceChatError):
    """音频转换错误"""
    pass


class ScenarioNotFoundError(VoiceChatError):
    """场景不存在"""
    def __init__(self, scenario_id: str):
        self.scenario_id = scenario_id
        super().__init__(f"场景不存在: {scenario_id}")


class ConversationNotFoundError(VoiceChatError):
    """会话不存在"""
    def __init__(self, conversation_id: str):
        self.conversation_id = conversation_id
        super().__init__(f"会话不存在: {conversation_id}")


class PhraseNotFoundError(VoiceChatError):
    """词汇不存在"""
    def __init__(self, entry_id: str):
        self.entry_id = entry_id
        super().__init__(f"词汇不存在: {entry_id}")
