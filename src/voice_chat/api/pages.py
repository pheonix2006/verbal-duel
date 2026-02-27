"""HTML 页面路由"""

import time
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from ..core.constants import STATIC_DIR

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def root():
    """主页 - 返回前端页面"""
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        with open(index_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 添加版本号参数防止缓存
        version = int(time.time())
        content = content.replace("/static/style.css", f"/static/style.css?v={version}")
        content = content.replace("/static/app.js", f"/static/app.js?v={version}")

        return content

    return """
    <html>
        <head><title>Voice Chat</title></head>
        <body>
            <h1>Voice Chat</h1>
            <p>前端文件未找到，请检查 static/index.html 是否存在。</p>
        </body>
    </html>
    """


@router.get("/lobby", response_class=HTMLResponse)
async def lobby():
    """口语练习大厅页面"""
    lobby_path = STATIC_DIR / "lobby.html"
    if lobby_path.exists():
        with open(lobby_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 添加版本号参数防止缓存
        version = int(time.time())
        content = content.replace("/static/style.css", f"/static/style.css?v={version}")
        content = content.replace("/static/lobby.js", f"/static/lobby.js?v={version}")

        return content

    return """
    <html>
        <head><title>Lobby</title></head>
        <body>
            <h1>Lobby</h1>
            <p>前端文件未找到，请检查 static/lobby.html 是否存在。</p>
        </body>
    </html>
    """


@router.get("/gallery", response_class=HTMLResponse)
async def gallery():
    """图鉴馆页面"""
    gallery_path = STATIC_DIR / "gallery.html"
    if gallery_path.exists():
        with open(gallery_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 添加版本号参数防止缓存
        version = int(time.time())
        content = content.replace("/static/style.css", f"/static/style.css?v={version}")
        content = content.replace("/static/gallery.js", f"/static/gallery.js?v={version}")

        return content

    return """
    <html>
        <head><title>Gallery</title></head>
        <body>
            <h1>Gallery</h1>
            <p>前端文件未找到，请检查 static/gallery.html 是否存在。</p>
        </body>
    </html>
    """
