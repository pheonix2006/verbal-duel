"""系统管理 API 路由"""

from datetime import datetime
from fastapi import APIRouter, HTTPException

from ..core import get_config, reset_config
from ..services import get_chat_manager, reset_chat_manager, reset_audio_processor

router = APIRouter()


@router.get("/config")
async def get_config_info():
    """
    获取配置信息（隐藏敏感信息）

    返回当前配置的状态，不暴露 API Key
    """
    config = get_config()

    return {
        "model": config.model,
        "base_url": config.openrouter_base_url,
        "has_api_key": bool(config.openrouter_api_key),
        "default_system_prompt": config.default_system_prompt,
        "convert_audio_backend": config.convert_audio_backend,
        "audio_format": "wav" if config.convert_audio_backend else "pcm16"
    }


@router.post("/reload-config")
async def reload_config():
    """
    重新加载配置文件

    当 config.json 被修改后，可以调用此接口重新加载
    """
    try:
        reset_config()
        reset_chat_manager()

        # 同时重置音频处理器
        reset_audio_processor()

        return {
            "status": "success",
            "message": "配置已重新加载"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"重新加载配置失败: {str(e)}"
        )


@router.post("/reset-audio-processor")
async def reset_audio_processor_endpoint():
    """
    重置音频处理器

    当 audio.py 被修改后，调用此接口重新初始化音频处理器
    """
    reset_audio_processor()

    return {
        "status": "success",
        "message": "音频处理器已重置"
    }


@router.get("/health")
async def health_check():
    """
    健康检查接口

    检查服务是否正常运行
    """
    config = get_config()
    chat_manager = get_chat_manager()

    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "config_loaded": config is not None,
            "chat_manager_initialized": chat_manager is not None,
            "api_key_configured": bool(config.openrouter_api_key)
        }
    }
