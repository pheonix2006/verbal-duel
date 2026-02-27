"""聚合所有 API 路由"""

from fastapi import APIRouter

from .chat import router as chat_router
from .conversation import router as conversation_router
from .scenario import router as scenario_router
from .luna import router as luna_router
from .shadow import router as shadow_router
from .gallery import router as gallery_router
from .report import router as report_router
from .system import router as system_router
from .pages import router as pages_router

# 创建主路由器
api_router = APIRouter()

# 注册所有子路由
api_router.include_router(chat_router)
api_router.include_router(conversation_router)
api_router.include_router(scenario_router)
api_router.include_router(luna_router)
api_router.include_router(shadow_router)
api_router.include_router(gallery_router)
api_router.include_router(report_router)
api_router.include_router(system_router)
api_router.include_router(pages_router)

__all__ = ["api_router"]
