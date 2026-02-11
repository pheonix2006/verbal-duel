"""
FastAPI 主入口
语音对话 Web 应用的 API 服务
"""

import json
import logging
import os
from datetime import datetime
from typing import Optional, List, Dict
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

from backend.config import get_config, reset_config
from backend.chat import get_chat_manager, reset_chat_manager
from backend.audio import get_audio_processor

# 配置日志（同时输出到控制台和文件）
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("debug.log", encoding='utf-8'),
        logging.StreamHandler()  # 控制台输出
    ],
    force=True  # 强制重新配置
)
logger = logging.getLogger(__name__)

# 降低第三方库的日志级别，减少控制台噪音
logging.getLogger("openai").setLevel(logging.WARNING)
logging.getLogger("openai._base_client").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)

# 直接文件日志作为备份
DEBUG_LOG = "E:\\Project\\English\\direct_debug.log"

def write_debug(msg):
    """直接写入调试日志到文件"""
    with open(DEBUG_LOG, "a", encoding="utf-8") as f:
        f.write(f"{msg}\n")
    print(f"[DIRECT DEBUG] {msg}")  # 同时打印到控制台


# ============== 请求/响应模型 ==============

class ChatRequest(BaseModel):
    """聊天请求模型"""
    audio: str  # base64 编码的音频
    format: str = "webm"  # 音频格式
    system_prompt: Optional[str] = None  # 可选的系统提示词


class ChatResponse(BaseModel):
    """聊天响应模型"""
    audio: Optional[str] = None  # base64 编码的响应音频
    text: Optional[str] = None  # 响应文字
    format: str = "wav"  # 音频格式
    error: Optional[str] = None  # 错误信息


class HistoryItem(BaseModel):
    """历史记录项模型"""
    role: str
    content: str


class ExportData(BaseModel):
    """导出数据模型"""
    conversations: List[HistoryItem]
    export_time: str
    model: str
    total_messages: int


# ============== 应用初始化 ==============

app = FastAPI(
    title="Voice Chat",
    description="基于 gpt-audio-mini 的语音对话 Web 应用",
    version="0.1.0"
)

# 获取项目根目录
ROOT_DIR = Path(__file__).parent
STATIC_DIR = ROOT_DIR / "static"

# 挂载静态文件目录
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ============== 辅助函数 ==============

def get_model_info() -> Dict:
    """获取模型信息"""
    config = get_config()
    return {
        "model": config.model,
        "base_url": config.openrouter_base_url,
        "has_api_key": bool(config.openrouter_api_key)
    }


# ============== 路由定义 ==============

@app.get("/favicon.ico")
async def favicon():
    """处理浏览器图标请求，避免 404 日志"""
    return Response(status_code=204)  # 204 No Content，浏览器不再请求


@app.get("/", response_class=HTMLResponse)
async def root():
    """主页 - 返回前端页面"""
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        with open(index_path, "r", encoding="utf-8") as f:
            return f.read()

    return """
    <html>
        <head><title>Voice Chat</title></head>
        <body>
            <h1>Voice Chat</h1>
            <p>前端文件未找到，请检查 static/index.html 是否存在。</p>
        </body>
    </html>
    """


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    聊天接口

    接收用户音频，返回 AI 的语音和文字回复
    """
    write_debug("=" * 50)
    write_debug("CHAT 端点被调用")

    chat_manager = get_chat_manager()
    audio_processor = get_audio_processor()

    # 调试日志（使用 logger）
    write_debug(f"[DEBUG /chat] 输入格式: {request.format}")
    write_debug(f"[DEBUG /chat] 输入音频 base64 长度: {len(request.audio)} 字符")

    # 验证音频数据
    if not audio_processor.validate_audio_data(request.audio):
        write_debug("[DEBUG /chat] 音频验证失败")
        return ChatResponse(
            error="无效的音频数据"
        )

    # 转换音频格式 (webm -> wav)
    write_debug(f"[DEBUG /chat] 开始音频转换 {request.format} -> wav")
    wav_base64 = audio_processor.process_input_audio(
        request.audio,
        request.format
    )

    if not wav_base64:
        write_debug("[DEBUG /chat] 音频转换失败")
        return ChatResponse(
            error="音频格式转换失败，请确保已安装 ffmpeg"
        )

    write_debug(f"[DEBUG /chat] 转换成功，WAV base64 长度: {len(wav_base64)} 字符")

    # 调用聊天 API
    write_debug("[DEBUG /chat] 调用 chat_manager.chat...")
    response_audio, response_text, error = chat_manager.chat(
        wav_base64,
        request.system_prompt
    )

    if error:
        write_debug(f"[DEBUG /chat] chat_manager.chat 返回错误: {error}")
        return ChatResponse(error=error)

    write_debug(f"[DEBUG /chat] 返回响应")
    if response_audio:
        write_debug(f"[DEBUG /chat] 响应音频 base64 长度: {len(response_audio)} 字符")
    else:
        write_debug("[DEBUG /chat] 响应音频为 None")

    write_debug("=" * 50)

    return ChatResponse(
        audio=response_audio,
        text=response_text,
        format="wav"
    )


@app.get("/history", response_model=List[HistoryItem])
async def get_history():
    """
    获取对话历史

    返回当前会话的所有对话记录
    """
    chat_manager = get_chat_manager()
    history = chat_manager.get_history_summary()

    return [
        HistoryItem(role=item["role"], content=item["content"])
        for item in history
    ]


@app.post("/clear")
async def clear_history():
    """
    清空对话历史

    清除当前会话的所有对话记录
    """
    chat_manager = get_chat_manager()
    chat_manager.clear_history()

    return {
        "status": "success",
        "message": "对话历史已清空"
    }


@app.get("/export", response_model=ExportData)
async def export_history():
    """
    导出对话历史

    以 JSON 格式导出完整的对话记录
    """
    chat_manager = get_chat_manager()
    config = get_config()

    history = chat_manager.get_history_summary()

    return ExportData(
        conversations=[
            HistoryItem(role=item["role"], content=item["content"])
            for item in history
        ],
        export_time=datetime.now().isoformat(),
        model=config.model,
        total_messages=len(history)
    )


@app.get("/config")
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


@app.post("/reload-config")
async def reload_config():
    """
    重新加载配置文件

    当 config.json 被修改后，可以调用此接口重新加载
    """
    try:
        reset_config()
        reset_chat_manager()
        
        # 同时重置音频处理器
        from backend.audio import reset_audio_processor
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


@app.post("/reset-audio-processor")
async def reset_audio_processor_endpoint():
    """
    重置音频处理器
    
    当 audio.py 被修改后，调用此接口重新初始化音频处理器
    """
    from backend.audio import reset_audio_processor
    reset_audio_processor()
    
    return {
        "status": "success",
        "message": "音频处理器已重置"
    }


@app.get("/health")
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


# ============== 错误处理 ==============

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    return JSONResponse(
        status_code=500,
        content={
            "error": "内部服务器错误",
            "detail": str(exc)
        }
    )


# ============== 主函数 ==============

def kill_processes_on_port(port: int) -> None:
    """
    终止占用指定端口的进程
    
    Args:
        port: 要清理的端口号
    """
    import subprocess
    import platform
    
    system = platform.system()
    
    try:
        if system == "Windows":
            # Windows: 使用 netstat 和 taskkill
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                encoding="gbk",
                errors="ignore"
            )
            
            lines = result.stdout.split("\n")
            pids_to_kill = set()
            
            for line in lines:
                if f":{port}" in line and "LISTENING" in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = parts[-1]
                        if pid.isdigit():
                            pids_to_kill.add(pid)
            
            for pid in pids_to_kill:
                try:
                    subprocess.run(
                        ["taskkill", "/F", "/PID", pid],
                        capture_output=True,
                        text=True
                    )
                    print(f"已终止进程 PID={pid} (端口 {port})")
                except Exception as e:
                    print(f"终止进程 {pid} 失败: {e}")
                    
        else:
            # Linux/Mac: 使用 lsof
            result = subprocess.run(
                ["lsof", "-t", "-i", f":{port}"],
                capture_output=True,
                text=True
            )
            
            pids = result.stdout.strip().split("\n")
            for pid in pids:
                if pid.isdigit():
                    try:
                        subprocess.run(
                            ["kill", "-9", pid],
                            capture_output=True
                        )
                        print(f"已终止进程 PID={pid} (端口 {port})")
                    except Exception as e:
                        print(f"终止进程 {pid} 失败: {e}")
                        
    except Exception as e:
        print(f"清理端口 {port} 时出错: {e}")

def main():
    """启动服务器"""
    import time
    
    config = get_config()
    
    # 清理占用端口的进程
    PORT = 8001
    print(f"正在检查端口 {PORT}...")
    kill_processes_on_port(PORT)
    time.sleep(1)  # 等待端口释放

    # 检查 API Key
    if not config.openrouter_api_key:
        print("=" * 50)
        print("警告: 未配置 OpenRouter API Key")
        print("请在 config.json 中设置 openrouter_api_key")
        print("或设置环境变量 OPENROUTER_API_KEY")
        print("=" * 50)

    print("\n" + "=" * 50)
    print("Voice Chat 语音对话服务")
    print("=" * 50)
    print(f"模型: {config.model}")
    print(f"API 地址: {config.openrouter_base_url}")
    print(f"API Key 已配置: {'是' if config.openrouter_api_key else '否'}")
    print("=" * 50)
    print(f"\n访问 http://localhost:{PORT} 开始使用\n")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=PORT,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    main()
