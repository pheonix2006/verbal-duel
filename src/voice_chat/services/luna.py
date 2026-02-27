"""
Luna 助手模块

Luna 是用户的固定通讯官（类似 Jarvis/Cortana），她：
- 拥有场景 JSON 的完整 Schema，知道 NPC 的隐藏动机
- 能实时读取 Shadow Evaluator 的分析流
- 可以调取用户的"个人黑话本"和"历史错题库"
- 负责在用户召唤时"暂停"对话，拉开现实与戏里的帷幕
- 记得用户的历史表现，能说出："嘿，上次在咖啡馆你好像也卡在了这个表达上"
"""

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict


@dataclass
class NotebookEntry:
    """黑话本条目 - 用于保存学到的地道表达"""
    entry_id: str
    phrase: str  # 地道表达
    meaning: str  # 含义/用法
    context: str  # 使用场景
    tags: List[str]  # 标签（如：商务、日常、习语）
    created_at: str

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "NotebookEntry":
        """从字典创建"""
        return cls(**data)


@dataclass
class UserMistake:
    """用户历史错题 - 记录常犯错误"""
    mistake_id: str
    original: str  # 原始错误表达
    correction: str  # 正确表达
    scenario_context: str  # 发生错误的场景
    timestamp: str
    resolved: bool  # 是否已解决

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "UserMistake":
        """从字典创建"""
        return cls(**data)


@dataclass
class UserState:
    """用户状态 - 全局游戏化进度"""
    xp: int = 0  # 经验值
    level: int = 1  # 等级
    total_conversations: int = 0  # 总对话次数
    streak_days: int = 0  # 连续学习天数

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "UserState":
        """从字典创建"""
        return cls(**data)


class LunaManager:
    """
    Luna 管理器

    负责：
    - 存储/加载黑话本
    - 存储/加载错题记录
    - 管理/加载用户状态
    - 保存到 data/luna.json
    """

    def __init__(self, storage_path: Optional[str] = None):
        """初始化 Luna 管理器"""
        if storage_path is None:
            # 从 services/ 向上 3 层到项目根目录
            root_dir = Path(__file__).parent.parent.parent.parent
            storage_path = root_dir / "data" / "luna.json"
        self.storage_path = Path(storage_path)

        # 初始化数据
        self._user_state: Optional[UserState] = None
        self._notebook: Dict[str, NotebookEntry] = {}
        self._mistakes: Dict[str, UserMistake] = {}

        # 加载数据
        self._load_data()

    def _load_data(self):
        """从文件加载数据"""
        if self.storage_path.exists():
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)

                # 加载用户状态
                state_data = data.get("user_state")
                if state_data:
                    self._user_state = UserState.from_dict(state_data)
                else:
                    self._user_state = UserState()

                # 加载黑话本
                for entry_data in data.get("notebook", []):
                    entry = NotebookEntry.from_dict(entry_data)
                    self._notebook[entry.entry_id] = entry

                # 加载错题记录
                for mistake_data in data.get("mistakes", []):
                    mistake = UserMistake.from_dict(mistake_data)
                    self._mistakes[mistake.mistake_id] = mistake
        else:
            # 创建默认状态
            self._user_state = UserState()

    def _save_data(self):
        """保存数据到文件"""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "user_state": self._user_state.to_dict() if self._user_state else None,
            "notebook": [e.to_dict() for e in self._notebook.values()],
            "mistakes": [m.to_dict() for m in self._mistakes.values()]
        }
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ============ 用户状态管理 ============

    def get_user_state(self) -> UserState:
        """获取用户状态"""
        if self._user_state is None:
            self._user_state = UserState()
        return self._user_state

    def update_user_state(
        self,
        xp: Optional[int] = None,
        level: Optional[int] = None,
        total_conversations: Optional[int] = None,
        streak_days: Optional[int] = None
    ) -> UserState:
        """更新用户状态"""
        state = self.get_user_state()

        if xp is not None:
            state.xp = xp
        if level is not None:
            state.level = level
        if total_conversations is not None:
            state.total_conversations = total_conversations
        if streak_days is not None:
            state.streak_days = streak_days

        self._save_data()
        return state

    def add_xp(self, amount: int) -> UserState:
        """添加经验值（自动处理升级）"""
        state = self.get_user_state()
        state.xp += amount

        # 每 100 XP 升一级
        new_level = (state.xp // 100) + 1
        if new_level > state.level:
            state.level = new_level

        self._save_data()
        return state

    # ============ 黑话本管理 ============

    def get_notebook_entries(self) -> List[NotebookEntry]:
        """获取所有黑话本条目"""
        return list(self._notebook.values())

    def add_notebook_entry(
        self,
        phrase: str,
        meaning: str,
        context: str,
        tags: Optional[List[str]] = None
    ) -> NotebookEntry:
        """添加黑话本条目"""
        entry_id = str(uuid.uuid4())
        entry = NotebookEntry(
            entry_id=entry_id,
            phrase=phrase,
            meaning=meaning,
            context=context,
            tags=tags or [],
            created_at=datetime.now().isoformat()
        )
        self._notebook[entry_id] = entry
        self._save_data()
        return entry

    def delete_notebook_entry(self, entry_id: str) -> bool:
        """删除黑话本条目"""
        if entry_id in self._notebook:
            del self._notebook[entry_id]
            self._save_data()
            return True
        return False

    # ============ 错题记录管理 ============

    def get_mistakes(self) -> List[UserMistake]:
        """获取所有错题记录"""
        return list(self._mistakes.values())

    def add_mistake(
        self,
        original: str,
        correction: str,
        scenario_context: str
    ) -> UserMistake:
        """添加错题记录"""
        mistake_id = str(uuid.uuid4())
        mistake = UserMistake(
            mistake_id=mistake_id,
            original=original,
            correction=correction,
            scenario_context=scenario_context,
            timestamp=datetime.now().isoformat(),
            resolved=False
        )
        self._mistakes[mistake_id] = mistake
        self._save_data()
        return mistake

    def resolve_mistake(self, mistake_id: str) -> bool:
        """标记错题为已解决"""
        mistake = self._mistakes.get(mistake_id)
        if mistake:
            mistake.resolved = True
            self._save_data()
            return True
        return False

    def delete_mistake(self, mistake_id: str) -> bool:
        """删除错题记录"""
        if mistake_id in self._mistakes:
            del self._mistakes[mistake_id]
            self._save_data()
            return True
        return False


# ============ 单例模式 ============

_luna_manager: Optional[LunaManager] = None


def get_luna_manager() -> LunaManager:
    """获取 Luna 管理器实例（单例模式）"""
    global _luna_manager
    if _luna_manager is None:
        _luna_manager = LunaManager()
    return _luna_manager


def reset_luna_manager():
    """重置 Luna 管理器单例（用于测试）"""
    global _luna_manager
    _luna_manager = None
