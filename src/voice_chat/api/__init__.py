"""API 路由层"""

from .router import api_router
from .chat import router as chat_router
from .conversation import router as conversation_router
from .scenario import router as scenario_router
from .luna import router as luna_router
from .shadow import router as shadow_router
from .gallery import router as gallery_router
from .report import router as report_router
from .system import router as system_router
from .pages import router as pages_router

__all__ = [
    "api_router",
    "chat_router",
    "conversation_router",
    "scenario_router",
    "luna_router",
    "shadow_router",
    "gallery_router",
    "report_router",
    "system_router",
    "pages_router",
]
