"""场景管理模块"""
import json
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Union, Any
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class Scenario:
    """场景数据类 - 符合完整 Schema 定义"""
    # 必填字段（无默认值）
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
    player_constraints: List[str] = field(default_factory=list)
    primary_goal: str = ""
    primary_success_criteria: str = ""
    secondary_goals: Any = field(default_factory=dict)
    hidden_goal: Optional[dict] = None
    vocab_booster: Any = field(default_factory=list)
    luna_briefing: str = ""
    luna_tips: List[str] = field(default_factory=list)
    cultural_notes: List[str] = field(default_factory=list)
    difficulty_tier: str = "intermediate"
    tags: List[str] = field(default_factory=list)
    version: str = "1.0.0"
    created_at: str = ""
    user_rating: Optional[float] = None
    play_count: int = 0

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Scenario":
        """从字典创建"""
        return cls(**data)


def normalize_secondary_goals(secondary_goals) -> List[dict]:
    """规范化 secondary_goals 数据格式

    将不同格式的 secondary_goals 转换为统一的列表套字典格式。

    Args:
        secondary_goals: 可能是以下格式之一：
            - Dict[str, dict]: {1: {"id": "...", "description": "...", ...}, ...}
            - Dict[str, str]: {"goal_id": "goal_description", ...}
            - List[dict]: [{"id": "...", "description": "...", ...}, ...]
            - None 或空值

    Returns:
        List[dict]: 统一的列表格式 [{"id": "...", "description": "...", ...}, ...]
    """
    # 处理 None 或空值
    if not secondary_goals:
        return []

    # 如果是字典格式，转换为列表格式
    if isinstance(secondary_goals, dict):
        result = []
        for key, value in secondary_goals.items():
            # 如果值是字典，保留所有字段并确保有 id
            if isinstance(value, dict):
                item = dict(value)  # 复制以避免修改原始数据
                if "id" not in item:
                    item["id"] = key
                result.append(item)
            else:
                # 简单的字符串值格式
                result.append({"id": key, "description": str(value)})
        return result

    # 如果是列表格式，确保每个项都有必要的字段
    if isinstance(secondary_goals, list):
        normalized = []
        for idx, item in enumerate(secondary_goals):
            # 确保每个项都是字典
            if not isinstance(item, dict):
                continue

            # 保留原始项的所有字段，只补充缺失的
            normalized_item = dict(item)
            if "id" not in normalized_item:
                normalized_item["id"] = f"goal_{idx}"
            if "description" not in normalized_item:
                normalized_item["description"] = ""
            normalized.append(normalized_item)
        return normalized

    # 其他类型返回空列表
    return []


class ScenarioManager:
    """场景管理器"""

    def __init__(self, storage_path: Optional[str] = None):
        """初始化场景管理器"""
        if storage_path is None:
            # 从 services/ 向上 3 层到项目根目录
            root_dir = Path(__file__).parent.parent.parent.parent
            storage_path = root_dir / "data" / "scenarios.json"
        self.storage_path = Path(storage_path)
        self._scenarios: Dict[str, Scenario] = {}
        self._load_scenarios()

    def _load_scenarios(self):
        """从文件加载场景"""
        if self.storage_path.exists():
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data.get("scenarios", []):
                    scenario = Scenario.from_dict(item)
                    self._scenarios[scenario.scenario_id] = scenario

    def _save_scenarios(self):
        """保存场景到文件"""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "scenarios": [s.to_dict() for s in self._scenarios.values()]
        }
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def create_scenario(
        self,
        title: str,
        setting: str,
        npc_name: str,
        npc_role: str,
        player_role: str,
        primary_goal: str,
        **kwargs
    ) -> Scenario:
        """创建新场景"""
        scenario_id = str(uuid.uuid4())
        scenario = Scenario(
            scenario_id=scenario_id,
            title=title,
            setting=setting,
            npc_name=npc_name,
            npc_role=npc_role,
            player_role=player_role,
            primary_goal=primary_goal,
            **kwargs
        )
        self._scenarios[scenario_id] = scenario
        self._save_scenarios()
        return scenario

    def get_scenario(self, scenario_id: str) -> Optional[Scenario]:
        """通过 ID 获取场景"""
        return self._scenarios.get(scenario_id)

    def list_scenarios(self) -> List[Scenario]:
        """列出所有场景"""
        return list(self._scenarios.values())

    def update_scenario(self, scenario_id: str, **kwargs) -> Optional[Scenario]:
        """更新场景"""
        scenario = self._scenarios.get(scenario_id)
        if scenario:
            for key, value in kwargs.items():
                if hasattr(scenario, key):
                    setattr(scenario, key, value)
            self._save_scenarios()
        return scenario

    def delete_scenario(self, scenario_id: str) -> bool:
        """删除场景"""
        if scenario_id in self._scenarios:
            del self._scenarios[scenario_id]
            self._save_scenarios()
            return True
        return False

    def save_scenario(self, scenario: Scenario) -> None:
        """保存或更新场景

        如果场景已存在，将覆盖原有数据。

        Args:
            scenario: 要保存的场景对象
        """
        self._scenarios[scenario.scenario_id] = scenario
        self._save_scenarios()


class ScenarioGenerator:
    """AI 场景生成器"""

    SYSTEM_PROMPT = """你是一个英语口语练习场景设计专家。
根据用户的偏好，生成一个有趣、有挑战性的对话场景。

场景应该：
1. 有明确的对话目标和冲突点
2. 适合练习日常英语或商务英语
3. 包含文化背景知识
4. 有一些可以学习的地道表达

请以 JSON 格式返回场景数据。"""

    def __init__(self, api_key: str, base_url: str = "https://openrouter.ai/api/v1", scenario_model: str = None):
        self.api_key = api_key
        self.base_url = base_url
        self.scenario_model = scenario_model  # 场景生成专用模型
        self._client = None

    @property
    def client(self):
        """延迟初始化 OpenAI 客户端"""
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
        return self._client

    def generate(
        self,
        user_preference: str = "",
        difficulty: str = "intermediate",
        scenario_type: str = "daily"
    ) -> Scenario:
        """生成新场景"""
        # 使用 format 模板避免 f-string 大括号转义问题
        prompt_template = """请生成一个英语口语练习场景。

用户偏好：{user_preference}
难度等级：{difficulty}
场景类型：{scenario_type}

请返回以下 JSON 格式：
{{
    "title": "场景标题",
    "setting": "场景描述（时间、地点、氛围）",
    "atmosphere": "场景氛围描述",
    "npc_name": "NPC名字",
    "npc_role": "NPC角色/职业",
    "npc_personality": "NPC性格特点",
    "npc_hidden_motive": "NPC的隐藏动机（增加真实感）",
    "npc_speech_style": "NPC的说话风格",
    "npc_opening_line": "NPC的开场白",
    "player_role": "玩家角色",
    "player_background": "玩家的背景信息",
    "player_constraints": ["约束1", "约束2"],
    "primary_goal": "主要目标",
    "primary_success_criteria": "成功标准",
    "secondary_goals": [
        {{"id": "goal_id", "description": "次要目标描述"}}
    ],
    "hidden_goal": {{
        "description": "隐藏目标描述",
        "trigger": "触发条件",
        "reward_text": "奖励文本"
    }},
    "vocab_booster": [
        {{"word": "单词", "meaning": "含义", "example": "例句"}}
    ],
    "luna_briefing": "Luna给玩家的简报（友好、鼓励的语气）",
    "luna_tips": ["提示1", "提示2"],
    "cultural_notes": ["文化背景提示"]
}}"""

        prompt = prompt_template.format(
            user_preference=user_preference or "随机",
            difficulty=difficulty,
            scenario_type=scenario_type
        )

        response = self._call_llm(prompt)
        return Scenario(
            scenario_id=str(uuid.uuid4()),
            version="1.0.0",
            created_at=datetime.now().isoformat(),
            difficulty_tier=difficulty,
            tags=[scenario_type],
            **response
        )

    def _call_llm(self, prompt: str) -> dict:
        """调用 LLM 生成场景"""
        import json
        import logging

        # 使用配置的场景生成模型（默认 MiniMax 更快）
        model = self.scenario_model or "openai/gpt-4o-mini"
        logging.info(f"[ScenarioGenerator] 使用模型: {model}")

        response = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content
        return json.loads(content)


# 全局实例
_scenario_manager: Optional[ScenarioManager] = None


def get_scenario_manager() -> ScenarioManager:
    """获取场景管理器实例（单例模式）"""
    global _scenario_manager
    if _scenario_manager is None:
        _scenario_manager = ScenarioManager()
    return _scenario_manager
