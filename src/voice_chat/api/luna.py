"""Luna API 路由"""

from fastapi import APIRouter

from ..models import LunaFeedbackRequest, NotebookEntryRequest
from ..services import get_luna_manager

router = APIRouter()


@router.get("/api/luna/state")
async def get_luna_state():
    """
    获取用户状态

    返回用户的经验值、等级、对话次数、连续学习天数等
    """
    manager = get_luna_manager()
    state = manager.get_user_state()
    return state.to_dict()


@router.get("/api/luna/notebook")
async def get_notebook():
    """
    获取黑话本

    返回用户保存的所有地道表达
    """
    manager = get_luna_manager()
    entries = manager.get_notebook_entries()
    return [e.to_dict() for e in entries]


@router.post("/api/luna/notebook")
async def add_notebook_entry(request: NotebookEntryRequest):
    """
    添加黑话本条目

    保存一个新的地道表达到用户的黑话本
    """
    manager = get_luna_manager()
    entry = manager.add_notebook_entry(
        phrase=request.phrase,
        meaning=request.meaning,
        context=request.context,
        tags=request.tags
    )
    return entry.to_dict()


@router.post("/api/luna/feedback")
async def luna_feedback(request: LunaFeedbackRequest):
    """
    请求 Luna 反馈

    Luna 使用用户的历史数据来提供个性化反馈
    """
    manager = get_luna_manager()
    state = manager.get_user_state()
    notebook = manager.get_notebook_entries()
    mistakes = manager.get_mistakes()

    # 构建上下文信息
    context_info = []
    if notebook:
        context_info.append(f"已学会 {len(notebook)} 个地道表达")
    if mistakes:
        unresolved = sum(1 for m in mistakes if not m.resolved)
        if unresolved > 0:
            context_info.append(f"有 {unresolved} 个待改进的问题")

    # 目前返回模拟反馈
    # TODO: 集成 LLM 生成个性化反馈
    response_text = f"嘿！让我看看你的数据..."
    if context_info:
        response_text += f" {', '.join(context_info)}。"
    else:
        response_text += " 你还没有太多练习记录，让我们开始吧！"

    response_text += f" 关于「{request.question}」..."

    if request.conversation_context:
        response_text += f" 在 {request.conversation_context} 这个场景中，你做得不错！"

    # 可以建议保存一个表达
    saved_phrase = None
    if notebook:
        saved_phrase = f"对了，记得我们学过的「{notebook[0].phrase}」吗？"

    return {
        "response": response_text,
        "saved_phrase": saved_phrase,
        "user_stats": {
            "xp": state.xp,
            "level": state.level,
            "total_conversations": state.total_conversations
        }
    }
