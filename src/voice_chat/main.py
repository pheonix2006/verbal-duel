"""FastAPI 应用入口（精简版）"""

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from src.voice_chat.api.router import api_router
from src.voice_chat.core.config import get_config
from src.voice_chat.core.constants import STATIC_DIR, DATA_DIR, LOG_FORMAT, DEFAULT_PORT

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler("debug.log", encoding="utf-8"),
        logging.StreamHandler()
    ],
    force=True
)
logger = logging.getLogger(__name__)

# 降低第三方库日志级别
for lib in ["openai", "httpcore", "httpx", "urllib3"]:
    logging.getLogger(lib).setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("应用启动")
    yield
    logger.info("应用关闭")


# 创建应用
app = FastAPI(
    title="Voice Chat",
    description="基于 gpt-audio-mini 的语音对话 Web 应用",
    version="0.1.0",
    lifespan=lifespan
)

# 挂载静态文件
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

if DATA_DIR.exists():
    app.mount("/data", StaticFiles(directory=str(DATA_DIR)), name="data")

# 注册路由
app.include_router(api_router)


# favicon 处理
@app.get("/favicon.ico")
async def favicon():
    """处理浏览器图标请求，避免 404 日志"""
    return Response(status_code=204)


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.exception("未处理的异常")
    return JSONResponse(
        status_code=500,
        content={"error": "内部服务器错误", "detail": str(exc)}
    )


# 端口清理辅助函数
def get_pids_on_port(port: int) -> set:
    """获取占用指定端口的进程 PID 集合"""
    import subprocess
    import re
    import platform

    system = platform.system()
    pids = set()

    try:
        if system == "Windows":
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                encoding="gbk",
                errors="ignore"
            )
            pattern = re.compile(rf":{port}\s")
            for line in result.stdout.split("\n"):
                if pattern.search(line) and "LISTENING" in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = parts[-1]
                        if pid.isdigit():
                            pids.add(int(pid))
        else:
            result = subprocess.run(
                ["lsof", "-t", "-i", f":{port}"],
                capture_output=True,
                text=True
            )
            for pid in result.stdout.strip().split("\n"):
                if pid.isdigit():
                    pids.add(int(pid))
    except Exception as e:
        logger.warning(f"获取端口 {port} 的进程信息时出错: {e}")

    return pids


def is_port_free(port: int) -> bool:
    """检查端口是否已释放（无进程占用）"""
    return len(get_pids_on_port(port)) == 0


def _process_exists(pid: int) -> bool:
    """检查进程是否真实存在（Windows）"""
    import subprocess
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return str(pid) in result.stdout and "No tasks" not in result.stdout
    except Exception:
        return False


def kill_processes_on_port(port: int, max_retries: int = 3, retry_delay: float = 0.5) -> bool:
    """终止占用指定端口的进程"""
    import subprocess
    import platform
    import time

    system = platform.system()

    for attempt in range(max_retries):
        pids = get_pids_on_port(port)

        if not pids:
            logger.info(f"端口 {port} 已空闲")
            return True

        try:
            if system == "Windows":
                for pid in pids:
                    if not _process_exists(pid):
                        continue
                    try:
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(pid)],
                            capture_output=True,
                            text=True,
                            timeout=10
                        )
                        logger.info(f"已终止进程树 PID={pid}")
                    except Exception:
                        pass
            else:
                for pid in pids:
                    subprocess.run(["kill", "-9", str(pid)], capture_output=True)

            time.sleep(retry_delay)

            if is_port_free(port):
                logger.info(f"端口 {port} 已成功释放")
                return True

        except Exception as e:
            logger.warning(f"清理端口 {port} 时出错: {e}")

    logger.warning(f"未能完全清理端口 {port}")
    return False


def main():
    """启动服务器"""
    config = get_config()

    # 清理占用端口的进程
    print(f"正在检查端口 {DEFAULT_PORT}...")
    kill_processes_on_port(DEFAULT_PORT)
    time.sleep(1)

    # 检查 API Key
    if not config.openrouter_api_key:
        print("=" * 50)
        print("警告: 未配置 OpenRouter API Key")
        print("请在 config.json 中设置 openrouter_api_key")
        print("=" * 50)

    print("\n" + "=" * 50)
    print("Voice Chat 语音对话服务")
    print("=" * 50)
    print(f"模型: {config.model}")
    print(f"API 地址: {config.openrouter_base_url}")
    print(f"API Key 已配置: {'是' if config.openrouter_api_key else '否'}")
    print("=" * 50)
    print(f"\n访问 http://localhost:{DEFAULT_PORT} 开始使用\n")

    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=DEFAULT_PORT,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    main()
