"""Shadow Evaluator API 路由"""

from fastapi import APIRouter, HTTPException

from ..models import (
    ShadowAnalysisRequest, ShadowAnalysisResponse,
    ShadowFeedbackRequest, ShadowFeedbackResponse,
    HUDPositiveFeedback, HUDCorrection, HUDFeedback
)
from ..services import get_shadow_evaluator, get_scenario_manager, reset_shadow_evaluator

router = APIRouter()


@router.post("/api/shadow/analyze", response_model=ShadowAnalysisResponse)
async def shadow_analyze(request: ShadowAnalysisRequest):
    """
    Shadow Evaluator 静默分析接口

    分析用户对话表现，返回目标进度、质量指标和反馈提示。
    Shadow Evaluator 在后台运行，不打扰用户的沉浸感。
    """
    # 获取场景数据
    scenario_manager = get_scenario_manager()
    scenario = scenario_manager.get_scenario(request.scenario_id)

    if not scenario:
        raise HTTPException(status_code=404, detail="场景不存在")

    # 转换场景为字典格式
    scenario_dict = scenario.to_dict()

    # 获取 Shadow Evaluator
    evaluator = get_shadow_evaluator()

    # 执行评估
    result = evaluator.evaluate_conversation(
        user_audio=request.user_audio,
        user_transcript=request.user_transcript,
        npc_response=request.npc_response,
        scenario=scenario_dict
    )

    return ShadowAnalysisResponse(
        objectives=result["objectives"],
        quality_metrics=result["quality_metrics"],
        feedback_hints=result["feedback_hints"],
        xp_gained=result["xp_gained"]
    )


@router.post("/api/shadow/quick-analyze")
async def shadow_quick_analyze(
    user_transcript: str,
    npc_response: str
):
    """
    Shadow Evaluator 快速分析接口

    不需要场景 ID，提供简化的快速分析。
    主要用于测试和演示。
    """
    evaluator = get_shadow_evaluator()

    # 使用空场景进行快速分析
    result = evaluator.evaluate_conversation(
        user_audio=None,
        user_transcript=user_transcript,
        npc_response=npc_response,
        scenario={}
    )

    return {
        "quality_metrics": result["quality_metrics"],
        "feedback_hints": result["feedback_hints"],
        "xp_gained": result["xp_gained"]
    }


@router.post("/api/shadow/feedback", response_model=ShadowFeedbackResponse)
async def shadow_feedback(request: ShadowFeedbackRequest):
    """
    Shadow Evaluator 实时 HUD 反馈接口

    在用户对话过程中，后台静默分析用户表现，返回 HUD 微光提示：
    - 正向反馈：地道表达、目标进展等
    - 纠正提示：语法错误、更好的表达方式（静默更新 Cheat Sheet）
    - 经验值奖励
    """
    evaluator = get_shadow_evaluator()
    manager = get_scenario_manager()
    scenario = manager.get_scenario(request.scenario_id)

    # 获取场景数据
    scenario_dict = scenario.to_dict() if scenario else {}

    # 调用 Shadow Evaluator 进行评估
    result = evaluator.evaluate_conversation(
        user_audio=None,  # 反馈端点不需要音频分析
        user_transcript=request.user_transcript,
        npc_response=request.npc_response,
        scenario=scenario_dict
    )

    # 构建 HUD 反馈
    hud_feedback = HUDFeedback(
        positive_feedback=[],
        corrections=[],
        cheat_sheet_updates=[],
        xp_gained=result.get("xp_gained", 0)
    )

    # 从 feedback_hints 中提取正向反馈
    for hint in result.get("feedback_hints", []):
        if "Native-like" in hint or "native" in hint.lower():
            # 提取地道表达奖励
            hud_feedback.positive_feedback.append(HUDPositiveFeedback(
                type="native_expression",
                message="Native-like Choice!",
                details={"hint": hint},
                xp_bonus=5
            ))
        elif "goal" in hint.lower() or "achieved" in hint.lower():
            hud_feedback.positive_feedback.append(HUDPositiveFeedback(
                type="goal_progress",
                message="Goal Progress!",
                details={"hint": hint},
                xp_bonus=10
            ))

    # 从质量指标中生成纠正提示
    quality = result.get("quality_metrics", {})
    grammar_score = quality.get("grammar_score", 1.0)
    if grammar_score < 0.7:
        hud_feedback.corrections.append(HUDCorrection(
            type="grammar",
            original=request.user_transcript,
            suggestion="Consider reviewing grammar for clearer expression.",
            explanation="Grammar score is below optimal."
        ))
        # 静默更新 Cheat Sheet
        hud_feedback.cheat_sheet_updates.append(
            "Grammar tip: Review sentence structure for clearer communication."
        )

    # 检查复杂度，如果太简单则建议挑战
    complexity = quality.get("complexity_level", "intermediate")
    if complexity == "simple":
        hud_feedback.cheat_sheet_updates.append(
            "Tip: Try using more complex sentence structures!"
        )

    # 构建目标进度
    objectives_progress = {}
    for obj_id, obj_data in result.get("objectives", {}).items():
        objectives_progress[obj_id] = {
            "achieved": obj_data.get("achieved", False),
            "progress": obj_data.get("progress", 0.0)
        }

    return ShadowFeedbackResponse(
        hud_feedback=hud_feedback,
        objectives_progress=objectives_progress
    )


@router.post("/api/shadow/reset")
async def shadow_reset():
    """
    重置 Shadow Evaluator

    清除当前的 Shadow Evaluator 实例。
    """
    reset_shadow_evaluator()
    return {
        "status": "success",
        "message": "Shadow Evaluator 已重置"
    }
