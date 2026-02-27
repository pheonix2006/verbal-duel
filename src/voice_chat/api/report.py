"""复盘报告 API 路由"""

from datetime import datetime
from fastapi import APIRouter, HTTPException

from ..models import ReportGenerateRequest, ReportResponse
from ..services import get_report_generator, reset_report_generator
from ..core import get_conversation, get_messages_by_conversation, get_session

router = APIRouter()

# 报告存储（简单实现，后续可迁移到数据库）
_report_cache: dict[str, dict] = {}


@router.post("/api/reports/generate", response_model=ReportResponse)
async def generate_report(request: ReportGenerateRequest):
    """
    生成复盘报告

    基于对话历史和 Shadow Evaluator 分析结果生成完整的复盘报告。
    报告包含：高光时刻、改进地图、幽灵对话、评分明细等。
    """
    conversation_id = request.conversation_id

    # 获取会话信息
    session = get_session()
    try:
        conversation = get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="会话不存在")

        # 获取消息历史
        messages = get_messages_by_conversation(conversation_id)

        # 获取场景标题
        scenario_title = request.scenario_title or conversation.title or "Unknown Scenario"

        # 构建对话数据
        conversation_data = {
            "conversation_id": conversation_id,
            "scenario_title": scenario_title,
            "created_at": conversation.created_at.isoformat() if conversation.created_at else datetime.now().isoformat(),
            "duration_seconds": 0,  # 需要根据消息时间计算
            "messages": [],
            "analyses": [],
        }

        # 转换消息格式
        for msg in messages:
            msg_dict = msg.to_dict()
            msg_data = {
                "role": msg.role,
                "content": msg.content,
                "analysis": {},  # 如果有存储的分析结果，可以在这里添加
            }
            conversation_data["messages"].append(msg_data)

        # 计算持续时间
        if messages:
            first_time = messages[0].created_at
            last_time = messages[-1].created_at
            if first_time and last_time:
                duration = (last_time - first_time).total_seconds()
                conversation_data["duration_seconds"] = int(duration)

        # 生成报告
        generator = get_report_generator()
        report = generator.generate_report(conversation_data)

        # 缓存报告
        _report_cache[conversation_id] = report.to_dict()

        return ReportResponse(**report.to_dict())

    finally:
        session.close()


@router.get("/api/reports/{conversation_id}", response_model=ReportResponse)
async def get_report(conversation_id: str):
    """
    获取复盘报告

    根据会话 ID 获取已生成的复盘报告。
    如果报告尚未生成，会自动触发生成。
    """
    # 检查缓存
    if conversation_id in _report_cache:
        return ReportResponse(**_report_cache[conversation_id])

    # 如果缓存中没有，自动生成
    return await generate_report(ReportGenerateRequest(conversation_id=conversation_id))


@router.delete("/api/reports/{conversation_id}")
async def delete_report(conversation_id: str):
    """
    删除复盘报告

    删除指定会话的复盘报告缓存。
    """
    if conversation_id in _report_cache:
        del _report_cache[conversation_id]
        return {"status": "success", "message": "报告已删除"}
    else:
        raise HTTPException(status_code=404, detail="报告不存在")


@router.post("/api/reports/reset")
async def reset_report_cache():
    """
    重置报告缓存

    清除所有缓存的复盘报告。
    """
    global _report_cache
    _report_cache = {}
    reset_report_generator()
    return {
        "status": "success",
        "message": "报告缓存已重置"
    }
