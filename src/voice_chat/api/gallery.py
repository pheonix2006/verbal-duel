"""Gallery 图鉴 API 路由"""

from fastapi import APIRouter, HTTPException

from ..models import PhraseRequest, PhraseUpdateRequest
from ..services import get_collection_manager

router = APIRouter()


@router.get("/api/phrases")
async def get_phrases(
    difficulty: str = None,
    mastered: bool = None,
    tags: str = None,
    source_scenario: str = None
):
    """
    获取词汇列表

    支持按难度、掌握状态、标签、来源场景筛选。
    """
    manager = get_collection_manager()

    # 构建筛选条件
    filters = {}
    if difficulty:
        filters["difficulty"] = difficulty
    if mastered is not None:
        filters["mastered"] = mastered
    if tags:
        filters["tags"] = tags.split(",")
    if source_scenario:
        filters["source_scenario"] = source_scenario

    phrases = manager.list_phrases(filters=filters)
    return [p.to_dict() for p in phrases]


@router.get("/api/phrases/statistics")
async def get_gallery_statistics():
    """
    获取图鉴统计信息

    返回总收集数、已掌握数、待练习数等统计信息。
    """
    manager = get_collection_manager()
    return manager.get_statistics()


@router.get("/api/phrases/{entry_id}")
async def get_phrase(entry_id: str):
    """
    获取单个词汇详情

    根据词汇 ID 获取详细信息。
    """
    manager = get_collection_manager()
    phrase = manager.get_phrase(entry_id)

    if not phrase:
        raise HTTPException(status_code=404, detail="词汇不存在")

    return phrase.to_dict()


@router.post("/api/phrases")
async def add_phrase(request: PhraseRequest):
    """
    添加新词汇

    将新的地道表达添加到图鉴中。
    """
    manager = get_collection_manager()

    entry = manager.add_phrase(
        phrase=request.phrase,
        meaning=request.meaning,
        example=request.example,
        context=request.context,
        difficulty=request.difficulty,
        tags=request.tags,
        source_scenario=request.source_scenario,
        source_scenario_title=request.source_scenario_title
    )

    return entry.to_dict()


@router.put("/api/phrases/{entry_id}")
async def update_phrase(entry_id: str, request: PhraseUpdateRequest):
    """
    更新词汇信息

    更新词汇的详情信息。
    """
    manager = get_collection_manager()
    phrase = manager.get_phrase(entry_id)

    if not phrase:
        raise HTTPException(status_code=404, detail="词汇不存在")

    # 更新字段
    if request.phrase is not None:
        phrase.phrase = request.phrase
    if request.meaning is not None:
        phrase.meaning = request.meaning
    if request.example is not None:
        phrase.example = request.example
    if request.context is not None:
        phrase.context = request.context
    if request.difficulty is not None:
        phrase.difficulty = request.difficulty
    if request.tags is not None:
        phrase.tags = request.tags
    if request.mastered is not None:
        phrase.mastered = request.mastered

    # 保存更新
    manager._save_data()

    return phrase.to_dict()


@router.post("/api/phrases/{entry_id}/master")
async def mark_phrase_mastered(entry_id: str):
    """
    标记词汇为已掌握

    将指定词汇标记为已掌握状态。
    """
    manager = get_collection_manager()
    phrase = manager.mark_mastered(entry_id)

    if not phrase:
        raise HTTPException(status_code=404, detail="词汇不存在")

    return phrase.to_dict()


@router.post("/api/phrases/{entry_id}/practice")
async def practice_phrase(entry_id: str):
    """
    标记练习词汇

    增加词汇的练习次数，达到阈值后自动标记为已掌握。
    """
    manager = get_collection_manager()
    phrase = manager.increment_practice(entry_id)

    if not phrase:
        raise HTTPException(status_code=404, detail="词汇不存在")

    return phrase.to_dict()


@router.delete("/api/phrases/{entry_id}")
async def delete_phrase(entry_id: str):
    """
    删除词汇

    从图鉴中删除指定的词汇条目。
    """
    manager = get_collection_manager()
    success = manager.delete_phrase(entry_id)

    if not success:
        raise HTTPException(status_code=404, detail="词汇不存在")

    return {"success": True}
