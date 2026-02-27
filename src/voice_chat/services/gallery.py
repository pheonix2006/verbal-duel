"""Gallery 图鉴系统模块

实现词汇收集和图鉴管理功能：
- PhraseEntry: 词汇条目数据类
- CollectionManager: 收藏管理器
- 自动收集地道表达
"""
import json
import uuid
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any


logger = logging.getLogger(__name__)


# ============== 数据类定义 ==============

@dataclass
class PhraseEntry:
    """词汇条目 - 图鉴中的单个词汇记录

    属性:
        entry_id: 唯一标识符
        phrase: 地道表达/短语
        meaning: 含义说明
        example: 例句
        context: 使用场景描述
        difficulty: 难度等级 (beginner/intermediate/advanced)
        tags: 标签列表（场景类型，如：idiom, business, daily）
        source_scenario: 来源场景 ID
        source_scenario_title: 来源场景标题
        mastered: 是否已掌握
        practice_count: 练习次数
        created_at: 创建时间（ISO 格式）
    """
    entry_id: str
    phrase: str
    meaning: str
    example: str
    context: str
    difficulty: str
    tags: List[str]
    source_scenario: str
    source_scenario_title: str
    mastered: bool = False
    practice_count: int = 0
    created_at: str = ""

    # 掌握阈值：练习次数达到此值后自动标记为已掌握
    MASTER_PRACTICE_THRESHOLD = 5

    def to_dict(self) -> dict:
        """转换为字典格式"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PhraseEntry":
        """从字典创建实例"""
        return cls(**data)

    def should_auto_master(self) -> bool:
        """检查是否应该自动标记为已掌握"""
        return self.practice_count >= self.MASTER_PRACTICE_THRESHOLD


# ============== CollectionManager 收藏管理器 ==============

class CollectionManager:
    """收藏管理器

    负责管理用户的词汇图鉴：
    - 添加新词汇
    - 查询词汇列表（支持筛选）
    - 更新词汇状态
    - 删除词汇
    - 获取统计信息
    """

    # 默认存储路径
    DEFAULT_STORAGE_PATH = "data/gallery.json"

    def __init__(self, storage_path: Optional[str] = None):
        """初始化收藏管理器

        Args:
            storage_path: 数据存储文件路径，默认为 data/gallery.json
        """
        if storage_path is None:
            # 从 services/ 向上 3 层到项目根目录
            root_dir = Path(__file__).parent.parent.parent.parent
            storage_path = root_dir / self.DEFAULT_STORAGE_PATH

        self.storage_path = Path(storage_path)
        self._phrases: Dict[str, PhraseEntry] = {}

        # 加载已有数据
        self._load_data()

    def _load_data(self):
        """从文件加载词汇数据"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                    # 加载词汇列表
                    for entry_data in data.get("phrases", []):
                        entry = PhraseEntry.from_dict(entry_data)
                        self._phrases[entry.entry_id] = entry

                    logger.debug(f"加载了 {len(self._phrases)} 个词汇条目")
            except (json.JSONDecodeError, KeyError) as e:
                logger.warning(f"加载图鉴数据失败: {e}，将创建新的数据文件")
                self._phrases = {}

    def _save_data(self):
        """保存词汇数据到文件"""
        # 确保目录存在
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "phrases": [entry.to_dict() for entry in self._phrases.values()],
            "updated_at": datetime.now().isoformat()
        }

        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.debug(f"保存了 {len(self._phrases)} 个词汇条目")

    # ============ CRUD 操作 ============

    def add_phrase(
        self,
        phrase: str,
        meaning: str,
        example: str,
        context: str,
        difficulty: str = "intermediate",
        tags: Optional[List[str]] = None,
        source_scenario: str = "",
        source_scenario_title: str = ""
    ) -> PhraseEntry:
        """添加新词汇到图鉴

        Args:
            phrase: 地道表达
            meaning: 含义
            example: 例句
            context: 使用场景
            difficulty: 难度等级
            tags: 标签列表
            source_scenario: 来源场景 ID
            source_scenario_title: 来源场景标题

        Returns:
            PhraseEntry: 创建的词汇条目
        """
        entry_id = str(uuid.uuid4())
        entry = PhraseEntry(
            entry_id=entry_id,
            phrase=phrase.strip(),
            meaning=meaning.strip(),
            example=example.strip(),
            context=context.strip(),
            difficulty=difficulty,
            tags=tags or [],
            source_scenario=source_scenario,
            source_scenario_title=source_scenario_title,
            mastered=False,
            practice_count=0,
            created_at=datetime.now().isoformat()
        )

        self._phrases[entry_id] = entry
        self._save_data()

        logger.info(f"添加新词汇: {phrase} (ID: {entry_id})")
        return entry

    def get_phrase(self, entry_id: str) -> Optional[PhraseEntry]:
        """获取单个词汇条目

        Args:
            entry_id: 词汇条目 ID

        Returns:
            PhraseEntry 或 None
        """
        return self._phrases.get(entry_id)

    def list_phrases(self, filters: Optional[dict] = None) -> List[PhraseEntry]:
        """列出词汇列表，支持筛选

        Args:
            filters: 筛选条件，可选字段：
                - difficulty: 难度等级
                - mastered: 掌握状态 (True/False)
                - tags: 标签列表（匹配任一标签即可）
                - source_scenario: 来源场景 ID

        Returns:
            List[PhraseEntry]: 筛选后的词汇列表
        """
        phrases = list(self._phrases.values())

        if not filters:
            return phrases

        # 应用筛选条件
        if "difficulty" in filters:
            difficulty = filters["difficulty"]
            phrases = [p for p in phrases if p.difficulty == difficulty]

        if "mastered" in filters:
            mastered = filters["mastered"]
            phrases = [p for p in phrases if p.mastered == mastered]

        if "tags" in filters:
            filter_tags = filters["tags"]
            if filter_tags:
                phrases = [
                    p for p in phrases
                    if any(tag in p.tags for tag in filter_tags)
                ]

        if "source_scenario" in filters:
            source = filters["source_scenario"]
            phrases = [p for p in phrases if p.source_scenario == source]

        # 按创建时间倒序排列
        phrases.sort(key=lambda x: x.created_at, reverse=True)

        return phrases

    def mark_mastered(self, entry_id: str) -> Optional[PhraseEntry]:
        """标记词汇为已掌握

        Args:
            entry_id: 词汇条目 ID

        Returns:
            更新后的 PhraseEntry 或 None
        """
        entry = self._phrases.get(entry_id)
        if not entry:
            return None

        entry.mastered = True
        self._save_data()

        logger.info(f"标记词汇为已掌握: {entry.phrase} (ID: {entry_id})")
        return entry

    def increment_practice(self, entry_id: str) -> Optional[PhraseEntry]:
        """增加词汇的练习次数

        Args:
            entry_id: 词汇条目 ID

        Returns:
            更新后的 PhraseEntry 或 None
        """
        entry = self._phrases.get(entry_id)
        if not entry:
            return None

        entry.practice_count += 1

        # 检查是否达到自动掌握阈值
        if entry.should_auto_master():
            entry.mastered = True
            logger.info(f"词汇自动标记为已掌握: {entry.phrase} (练习 {entry.practice_count} 次)")

        self._save_data()

        logger.debug(f"词汇练习次数增加: {entry.phrase} -> {entry.practice_count}")
        return entry

    def delete_phrase(self, entry_id: str) -> bool:
        """删除词汇条目

        Args:
            entry_id: 词汇条目 ID

        Returns:
            bool: 是否删除成功
        """
        if entry_id not in self._phrases:
            return False

        phrase = self._phrases[entry_id].phrase
        del self._phrases[entry_id]
        self._save_data()

        logger.info(f"删除词汇: {phrase} (ID: {entry_id})")
        return True

    def get_statistics(self) -> Dict[str, Any]:
        """获取图鉴统计信息

        Returns:
            dict: 统计信息，包含：
                - total_count: 总词汇数
                - mastered_count: 已掌握数量
                - pending_count: 待掌握数量
                - total_practice_count: 总练习次数
                - difficulty_breakdown: 按难度分类统计
                - tag_breakdown: 按标签分类统计
        """
        phrases = list(self._phrases.values())

        total_count = len(phrases)
        mastered_count = sum(1 for p in phrases if p.mastered)
        pending_count = total_count - mastered_count
        total_practice_count = sum(p.practice_count for p in phrases)

        # 按难度统计
        difficulty_breakdown: Dict[str, int] = {}
        for p in phrases:
            difficulty_breakdown[p.difficulty] = difficulty_breakdown.get(p.difficulty, 0) + 1

        # 按标签统计
        tag_breakdown: Dict[str, int] = {}
        for p in phrases:
            for tag in p.tags:
                tag_breakdown[tag] = tag_breakdown.get(tag, 0) + 1

        # 按来源场景统计
        scenario_breakdown: Dict[str, int] = {}
        for p in phrases:
            title = p.source_scenario_title or "未知场景"
            scenario_breakdown[title] = scenario_breakdown.get(title, 0) + 1

        return {
            "total_count": total_count,
            "mastered_count": mastered_count,
            "pending_count": pending_count,
            "total_practice_count": total_practice_count,
            "mastery_rate": round(mastered_count / total_count * 100, 1) if total_count > 0 else 0,
            "difficulty_breakdown": difficulty_breakdown,
            "tag_breakdown": tag_breakdown,
            "scenario_breakdown": scenario_breakdown
        }

    def add_from_native_expressions(
        self,
        expressions: List[str],
        source_scenario: str,
        source_scenario_title: str
    ) -> List[PhraseEntry]:
        """从地道表达列表批量添加到图鉴

        用于 Shadow Evaluator 检测到地道表达后自动收集

        Args:
            expressions: 地道表达列表
            source_scenario: 来源场景 ID
            source_scenario_title: 来源场景标题

        Returns:
            List[PhraseEntry]: 新添加的词汇条目
        """
        added_entries = []

        for expr in expressions:
            expr = expr.strip()
            if not expr:
                continue

            # 检查是否已存在
            exists = any(p.phrase.lower() == expr.lower() for p in self._phrases.values())
            if exists:
                continue

            # 简化版添加（自动补充基本信息）
            entry = self.add_phrase(
                phrase=expr,
                meaning=f"地道表达: {expr}",
                example=f"\"{expr}\" is a native English expression.",
                context="地道表达",
                difficulty="intermediate",
                tags=["native-expression"],
                source_scenario=source_scenario,
                source_scenario_title=source_scenario_title
            )
            added_entries.append(entry)

        if added_entries:
            logger.info(f"自动收集了 {len(added_entries)} 个地道表达")

        return added_entries


# ============== 全局实例管理 ==============

_collection_manager: Optional[CollectionManager] = None


def get_collection_manager() -> CollectionManager:
    """获取 CollectionManager 单例实例"""
    global _collection_manager
    if _collection_manager is None:
        _collection_manager = CollectionManager()
    return _collection_manager


def reset_collection_manager():
    """重置 CollectionManager 实例（用于测试）"""
    global _collection_manager
    _collection_manager = None
