"""
数据库模块
使用 SQLAlchemy ORM 管理 SQLite 数据库
"""

import os
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Generator

from sqlalchemy import (
    create_engine,
    String,
    DateTime,
    ForeignKey,
    Text,
    func,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    sessionmaker,
    Session,
)


# 数据库文件路径（从 src/voice_chat/core 向上 3 层到项目根）
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
AUDIO_DIR = DATA_DIR / "audio"
DB_PATH = DATA_DIR / "voice_chat.db"

# 确保数据目录存在
DATA_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# 数据库 URL
DATABASE_URL = f"sqlite:///{DB_PATH}"


class Base(DeclarativeBase):
    """ORM 基类"""
    pass


class Conversation(Base):
    """会话模型"""

    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    system_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # 关联消息
    messages: Mapped[List["Message"]] = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "title": self.title,
            "system_prompt": self.system_prompt,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Message(Base):
    """消息模型"""

    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE")
    )
    role: Mapped[str] = mapped_column(String(20))  # 'user' | 'assistant'
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    audio_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # 关联会话
    conversation: Mapped["Conversation"] = relationship(
        "Conversation", back_populates="messages"
    )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "role": self.role,
            "content": self.content,
            "audio_path": self.audio_path,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# 创建数据库引擎
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # SQLite 特有配置
    echo=False,  # 设置为 True 可查看 SQL 日志
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    获取数据库会话的上下文管理器

    用法:
        with get_session() as session:
            session.add(obj)
            session.commit()  # 调用方负责提交
            # 自动回滚（异常时）和关闭
    """
    session = SessionLocal()
    try:
        yield session
        # 注意：不在此处自动提交，由调用方决定何时提交
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db_path() -> str:
    """获取数据库文件路径"""
    return str(DB_PATH)


def get_audio_dir() -> str:
    """获取音频文件存储目录"""
    return str(AUDIO_DIR)


# ============ Conversation CRUD 操作 ============

def create_conversation(
    title: Optional[str] = None,
    system_prompt: Optional[str] = None,
) -> Conversation:
    """
    创建新会话

    Args:
        title: 会话标题
        system_prompt: 系统提示词

    Returns:
        创建的会话对象
    """
    conversation = Conversation(
        id=str(uuid.uuid4()),
        title=title,
        system_prompt=system_prompt,
    )
    with get_session() as session:
        session.add(conversation)
        session.commit()
        session.refresh(conversation)
    return conversation


def get_conversation(conversation_id: str) -> Optional[Conversation]:
    """
    获取指定会话

    Args:
        conversation_id: 会话 ID

    Returns:
        会话对象，不存在则返回 None
    """
    with get_session() as session:
        conversation = session.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        if conversation:
            # 分离对象以便在会话外使用
            session.expunge(conversation)
        return conversation


def get_all_conversations() -> List[Conversation]:
    """
    获取所有会话（按更新时间倒序）

    Returns:
        会话列表
    """
    with get_session() as session:
        conversations = session.query(Conversation).order_by(
            Conversation.updated_at.desc()
        ).all()
        # 分离对象以便在会话外使用
        for conv in conversations:
            session.expunge(conv)
        return conversations


def update_conversation(
    conversation_id: str,
    title: Optional[str] = None,
    system_prompt: Optional[str] = None,
) -> Optional[Conversation]:
    """
    更新会话

    Args:
        conversation_id: 会话 ID
        title: 新标题（可选）
        system_prompt: 新系统提示词（可选）

    Returns:
        更新后的会话对象，不存在则返回 None
    """
    with get_session() as session:
        conversation = session.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        if not conversation:
            return None

        if title is not None:
            conversation.title = title
        if system_prompt is not None:
            conversation.system_prompt = system_prompt

        session.commit()
        session.refresh(conversation)
        session.expunge(conversation)
        return conversation


def delete_conversation(conversation_id: str) -> bool:
    """
    删除会话（级联删除关联消息和音频文件）

    Args:
        conversation_id: 会话 ID

    Returns:
        是否删除成功
    """
    import shutil
    import logging
    logger = logging.getLogger(__name__)

    with get_session() as session:
        conversation = session.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        if not conversation:
            return False

        # 删除音频文件目录
        conv_audio_dir = AUDIO_DIR / conversation_id

        try:
            if conv_audio_dir.exists():
                shutil.rmtree(conv_audio_dir)
                logger.info(f"已删除会话 {conversation_id} 的音频目录")
        except Exception as e:
            logger.error(f"删除音频目录失败: {e}")
            # 即使文件删除失败，仍然继续删除数据库记录

        session.delete(conversation)
        session.commit()
        return True


# ============ Message CRUD 操作 ============

def create_message(
    conversation_id: str,
    role: str,
    content: Optional[str] = None,
    audio_path: Optional[str] = None,
) -> Message:
    """
    创建新消息

    Args:
        conversation_id: 会话 ID
        role: 角色 ('user' | 'assistant')
        content: 文字内容
        audio_path: 音频文件路径

    Returns:
        创建的消息对象

    Raises:
        ValueError: 当 role 不是 'user' 或 'assistant' 时
    """
    # 验证 role 参数
    if role not in ("user", "assistant"):
        raise ValueError(f"role 必须是 'user' 或 'assistant'，实际值: {role}")

    message = Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        role=role,
        content=content,
        audio_path=audio_path,
    )
    with get_session() as session:
        # 更新会话的 updated_at（先操作）
        conversation = session.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        if conversation:
            conversation.updated_at = datetime.now()

        # 添加并提交消息
        session.add(message)
        session.commit()
        session.refresh(message)

        # 分离消息对象
        session.expunge(message)
    return message


def get_messages_by_conversation(conversation_id: str) -> List[Message]:
    """
    获取会话的所有消息（按创建时间正序）

    Args:
        conversation_id: 会话 ID

    Returns:
        消息列表
    """
    with get_session() as session:
        messages = session.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.asc()).all()
        # 分离对象以便在会话外使用
        for msg in messages:
            session.expunge(msg)
        return messages


def delete_messages_by_conversation(conversation_id: str) -> int:
    """
    删除会话的所有消息

    Args:
        conversation_id: 会话 ID

    Returns:
        删除的消息数量
    """
    with get_session() as session:
        count = session.query(Message).filter(
            Message.conversation_id == conversation_id
        ).delete()
        session.commit()
        return count


def get_message(message_id: str) -> Optional[Message]:
    """
    获取指定消息

    Args:
        message_id: 消息 ID

    Returns:
        消息对象，不存在则返回 None
    """
    with get_session() as session:
        message = session.query(Message).filter(
            Message.id == message_id
        ).first()
        if message:
            session.expunge(message)
        return message


# ============ 初始化 ============

# 注意: 数据库不再在模块导入时自动初始化
# 需要由调用方显式调用 init_db() 来初始化数据库
# init_db()
