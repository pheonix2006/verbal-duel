"""
FastAPI 主入口
语音对话 Web
应用的 API 服务
"""

import json
import logging
import os
from datetime import datetime
from pydantic import Field, field_validator
from typing import Optional, List, Dict, Union, Any
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

from backend.config import get_config, reset_config
from backend.chat import get_chat_manager, reset_chat_manager
from backend.audio import get_audio_processor
from backend import database
from backend.scenario import ScenarioManager, ScenarioGenerator, get_scenario_manager
from backend.luna import LunaManager, get_luna_manager
from backend.shadow_evaluator import get_shadow_evaluator, reset_shadow_evaluator
from backend.gallery import get_collection_manager, reset_collection_manager
from backend.report_generator import (
    ReportGenerator,
    get_report_generator,
    reset_report_generator,
    ReportTemplate,
)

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
    conversation_id: Optional[str] = None  # 可选的会话 ID


class ConversationCreate(BaseModel):
    """创建会话请求模型"""
    title: Optional[str] = None
    system_prompt: Optional[str] = None


class ConversationUpdate(BaseModel):
    """更新会话请求模型"""
    title: str


class ConversationResponse(BaseModel):
    """会话响应模型"""
    id: str
    title: Optional[str] = None
    system_prompt: Optional[str] = None
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    """消息响应模型"""
    id: str
    conversation_id: str
    role: str
    content: Optional[str] = None
    audio_path: Optional[str] = None
    created_at: str


class ConversationDetail(BaseModel):
    """会话详情响应模型"""
    conversation: ConversationResponse
    messages: List[MessageResponse]


class ChatResponse(BaseModel):
    """聊天响应模型"""
    audio: Optional[str] = None  # base64 编码的响应音频
    text: Optional[str] = None  # 响应文字
    user_transcript: Optional[str] = None  # 用户音频的转录文字
    format: str = "wav"  # 音频格式
    error: Optional[str] = None
    shadow_evaluation: Optional[dict] = None  # Shadow Evaluator 评估结果  # 错误信息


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


class ScenarioGenerateRequest(BaseModel):
    """场景生成请求"""
    preference: str = ""
    difficulty: str = "intermediate"
    scenario_type: str = "daily"


class ScenarioChatRequest(BaseModel):
    """场景对话请求"""
    audio_base64: str
    scenario_id: str
    system_prompt: Optional[str] = None
    audio_format: str = "webm"


class ScenarioSaveRequest(BaseModel):
    """场景保存请求模型

    用于前端手动保存场景到场景库。
    字段与 backend.scenario.Scenario dataclass 保持一致。
    """
    model_config = {"extra": "allow"}  # 允许额外字段

    # 必填字段
    scenario_id: str
    title: str
    setting: str
    npc_name: str
    npc_role: str

    # 可选字段（有默认值）
    atmosphere: str = ""
    npc_personality: str = ""
    npc_hidden_motive: str = ""
    npc_speech_style: str = ""
    npc_opening_line: str = ""
    player_role: str = ""
    player_background: str = ""
    player_constraints: List[str] = []
    primary_goal: str = ""
    primary_success_criteria: str = ""
    # 使用 Any 类型来接受任何 JSON 值（不验证内部结构）
    secondary_goals: Any = None
    hidden_goal: Optional[dict] = None
    vocab_booster: Any = None
    luna_briefing: str = ""
    luna_tips: List[str] = []
    cultural_notes: List[str] = []
    difficulty_tier: str = "intermediate"
    tags: List[str] = []
    version: str = "1.0.0"
    created_at: str = ""
    user_rating: Optional[float] = None
    play_count: int = 0


class NotebookEntryRequest(BaseModel):
    """黑话本条目请求模型"""
    phrase: str
    meaning: str
    context: str
    tags: List[str] = []


class LunaFeedbackRequest(BaseModel):
    """Luna 反馈请求模型"""
    question: str
    conversation_context: Optional[str] = None


class ShadowAnalysisRequest(BaseModel):
    """Shadow Evaluator 分析请求模型"""
    user_audio: Optional[str] = None  # base64 编码的音频（可选）
    user_transcript: str  # 用户文字转录
    npc_response: str  # NPC 响应
    scenario_id: str  # 场景 ID
    conversation_history: List[dict] = []  # 对话历史（可选）


class ShadowObjectiveResponse(BaseModel):
    """目标状态响应"""
    primary: Optional[dict] = None
    secondary: Optional[dict] = None
    hidden: Optional[dict] = None


class ShadowAnalysisResponse(BaseModel):
    """Shadow Evaluator 分析响应模型"""
    objectives: dict  # 目标进度
    quality_metrics: dict  # 质量指标
    feedback_hints: List[str]  # 反馈提示
    xp_gained: int  # 获得经验


class HUDPositiveFeedback(BaseModel):
    """HUD 正向反馈（地道表达、优秀表现等）"""
    type: str  # "native_expression", "goal_progress", "excellent_pronunciation"
    message: str  # 显示给用户的消息
    details: Optional[dict] = None  # 额外详情
    xp_bonus: int = 0  # 经验奖励


class HUDCorrection(BaseModel):
    """HUD 纠正提示（语法错误、更好的表达方式）"""
    type: str  # "grammar", "vocabulary", "pronunciation"
    original: str  # 原始表达
    suggestion: str  # 建议表达
    explanation: Optional[str] = None  # 解释说明


class HUDFeedback(BaseModel):
    """HUD 反馈集合"""
    positive_feedback: List[HUDPositiveFeedback] = []
    corrections: List[HUDCorrection] = []
    cheat_sheet_updates: List[str] = []  # Cheat Sheet 静默更新
    xp_gained: int = 0


class ShadowFeedbackRequest(BaseModel):
    """Shadow Evaluator 实时反馈请求"""
    scenario_id: str
    user_transcript: str
    npc_response: str
    session_context: Optional[dict] = None  # 会话上下文（如轮次、历史等）


class ShadowFeedbackResponse(BaseModel):
    """Shadow Evaluator 实时反馈响应"""
    hud_feedback: HUDFeedback
    objectives_progress: dict = {}  # 目标进度（给前端显示进度条）


# ============== 应用初始化 ==============

# 场景管理器单例
_scenario_generator: Optional[ScenarioGenerator] = None

app = FastAPI(
    title="Voice Chat",
    description="基于 gpt-audio-mini 的语音对话 Web 应用",
    version="0.1.0"
)

# 获取项目根目录
ROOT_DIR = Path(__file__).parent
STATIC_DIR = ROOT_DIR / "static"
DATA_DIR = ROOT_DIR / "data"

# 挂载静态文件目录
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# 挂载数据目录（音频文件）
if DATA_DIR.exists():
    app.mount("/data", StaticFiles(directory=str(DATA_DIR)), name="data")


# ============== 辅助函数 ==============

def get_model_info() -> Dict:
    """获取模型信息"""
    config = get_config()
    return {
        "model": config.model,
        "base_url": config.openrouter_base_url,
        "has_api_key": bool(config.openrouter_api_key)
    }


def get_scenario_generator() -> ScenarioGenerator:
    """获取场景生成器实例"""
    global _scenario_generator
    if _scenario_generator is None:
        config = get_config()
        # 读取场景生成模型配置（默认使用 Minimax 更快）
        scenario_model = getattr(config, 'scenario_model', None)
        _scenario_generator = ScenarioGenerator(
            api_key=config.openrouter_api_key,
            base_url=config.openrouter_base_url,
            scenario_model=scenario_model
        )
    return _scenario_generator


# ============== 路由定义 ==============

@app.get("/favicon.ico")
async def favicon():
    """处理浏览器图标请求，避免 404 日志"""
    return Response(status_code=204)  # 204 No Content，浏览器不再请求


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库"""
    # 注意：测试时会替换数据库引擎，所以这里不需要重复初始化
    # 测试会直接调用 database.init_db()
    pass


@app.get("/", response_class=HTMLResponse)
async def root():
    """主页 - 返回前端页面"""
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        with open(index_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 添加版本号参数防止缓存
        import time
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


@app.get("/lobby", response_class=HTMLResponse)
async def lobby():
    """口语练习大厅页面"""
    lobby_path = STATIC_DIR / "lobby.html"
    if lobby_path.exists():
        with open(lobby_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 添加版本号参数防止缓存
        import time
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


@app.get("/gallery", response_class=HTMLResponse)
async def gallery():
    """图鉴馆页面"""
    gallery_path = STATIC_DIR / "gallery.html"
    if gallery_path.exists():
        with open(gallery_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 添加版本号参数防止缓存
        import time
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


@app.post("/chat")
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
    # 注意：音频已转换为 WAV 格式，所以 audio_format 必须是 "wav"
    write_debug("[DEBUG /chat] 调用 chat_manager.chat...")
    response_audio, response_text, error, conversation_id, user_transcript = chat_manager.chat(
        wav_base64,
        request.system_prompt,
        request.conversation_id,
        save_audio=True,  # 启用音频文件保存
        audio_format="wav"  # 传入转换后的格式
    )

    if error:
        write_debug(f"[DEBUG /chat] chat_manager.chat 返回错误: {error}")
        return ChatResponse(error=error)

    write_debug(f"[DEBUG /chat] 返回响应, conversation_id={conversation_id}")
    if response_audio:
        write_debug(f"[DEBUG /chat] 响应音频 base64 长度: {len(response_audio)} 字符")
    else:
        write_debug("[DEBUG /chat] 响应音频为 None")

    write_debug("=" * 50)

    return ChatResponse(
        audio=response_audio,
        text=response_text,
        user_transcript=user_transcript,
        format="wav"
    )


@app.get("/history", response_model=List[HistoryItem])
async def get_history(conversation_id: Optional[str] = None):
    """
    获取对话历史

    返回指定会话的所有对话记录
    """
    chat_manager = get_chat_manager()
    history = chat_manager.get_history_summary(conversation_id)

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


# ============== 场景 API 端点 ==============

@app.get("/api/scenarios")
def list_scenarios():
    """列出所有场景"""
    manager = get_scenario_manager()
    scenarios = manager.list_scenarios()
    return [s.to_dict() for s in scenarios]


@app.get("/api/scenarios/{scenario_id}")
def get_scenario_endpoint(scenario_id: str):
    """获取单个场景"""
    manager = get_scenario_manager()
    scenario = manager.get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="场景不存在")
    return scenario.to_dict()


@app.post("/api/scenarios/generate")
def generate_scenario(request: ScenarioGenerateRequest):
    """生成新场景（不自动保存）"""
    try:
        generator = get_scenario_generator()

        scenario = generator.generate(
            user_preference=request.preference,
            difficulty=request.difficulty,
            scenario_type=request.scenario_type
        )

        # 不再自动保存，只返回场景数据
        return scenario.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/scenarios/{scenario_id}")
def delete_scenario_endpoint(scenario_id: str):
    """删除场景"""
    manager = get_scenario_manager()
    success = manager.delete_scenario(scenario_id)
    if not success:
        raise HTTPException(status_code=404, detail="场景不存在")
    return {"success": True}


@app.post("/api/scenarios/save")
def save_scenario(request: ScenarioSaveRequest):
    """保存场景到场景库

    允许前端手动保存场景。如果场景已存在，将覆盖原有数据。
    """
    from backend.scenario import Scenario

    manager = get_scenario_manager()

    # 从请求数据创建 Scenario 对象
    scenario = Scenario(**request.model_dump())

    # 保存到场景库（如果已存在则覆盖）
    manager.save_scenario(scenario)

    return {"success": True, "scenario_id": scenario.scenario_id}


@app.post("/api/scenario-chat")
def scenario_chat(request: ScenarioChatRequest):
    """场景对话（使用场景设定的 NPC 角色）"""
    manager = get_scenario_manager()
    scenario = manager.get_scenario(request.scenario_id)

    if not scenario:
        raise HTTPException(status_code=404, detail="场景不存在")

    # 构建场景特定的系统提示词
    # 基础部分
    prompt_parts = [f"""你现在要扮演一个角色进行英语对话练习。

【场景设定】
{scenario.setting}"""]

    # 场景氛围（可选）
    if scenario.atmosphere:
        prompt_parts.append(f"""
【场景氛围】
{scenario.atmosphere}""")

    # NPC 角色信息
    prompt_parts.append(f"""
【你扮演的角色】
姓名：{scenario.npc_name}
角色：{scenario.npc_role}
性格：{scenario.npc_personality}
说话风格：{scenario.npc_speech_style}
隐藏动机：{scenario.npc_hidden_motive}""")

    # 玩家信息
    prompt_parts.append(f"""
【对话者（用户）】
角色：{scenario.player_role}
背景：{scenario.player_background}""")

    # 玩家约束（可选）
    if scenario.player_constraints:
        constraints_text = "\n".join(f"- {c}" for c in scenario.player_constraints)
        prompt_parts.append(f"""
【玩家约束】
{constraints_text}""")

    # 目标系统（给 AI 的上帝视角）
    objectives_parts = []
    if scenario.primary_goal:
        obj_text = f"主要目标：{scenario.primary_goal}"
        if scenario.primary_success_criteria:
            obj_text += f"\n成功标准：{scenario.primary_success_criteria}"
        objectives_parts.append(obj_text)

    if scenario.secondary_goals:
        # 规范化数据格式（兼容字典和列表两种格式）
        from backend.scenario import normalize_secondary_goals
        normalized_goals = normalize_secondary_goals(scenario.secondary_goals)
        if normalized_goals:
            secondary_text = "\n".join(
                f"- {g.get('description') or g.get('id') or '未知目标'}"
                for g in normalized_goals
            )
            objectives_parts.append(f"次要挑战目标：\n{secondary_text}")

    if objectives_parts:
        prompt_parts.append(f"""
【用户的目标（你知道，但不要直接告诉用户）】
{chr(10).join(objectives_parts)}""")

    # 隐藏目标（特殊处理：AI 知道但绝不能透露）
    if scenario.hidden_goal:
        hidden_desc = scenario.hidden_goal.get('description', '')
        hidden_trigger = scenario.hidden_goal.get('trigger', '')
        prompt_parts.append(f"""
【隐藏目标（绝对机密 - 永远不要直接告诉用户）】
{hidden_desc}
触发条件：{hidden_trigger}
注意：只有当用户自然地触发展示出相关行为时，你可以通过 NPC 的反应（如微笑、放松语气）来暗示进展，但绝不能明说。""")

    # 词汇补给包（AI 的知识储备）
    if scenario.vocab_booster:
        vocab_items = []
        for item in scenario.vocab_booster:
            word = item.get('word', item.get('phrase', ''))
            meaning = item.get('meaning', item.get('context', item.get('usage', '')))
            example = item.get('example', '')
            if word:
                vocab_line = f"- {word}: {meaning}"
                if example:
                    vocab_line += f"\n  例: {example}"
                vocab_items.append(vocab_line)
        if vocab_items:
            prompt_parts.append(f"""
【词汇补给包（你的知识储备，可在对话中自然使用）】
{chr(10).join(vocab_items)}""")

    # 文化背景提示（AI 的文化知识）
    if scenario.cultural_notes:
        cultural_text = "\n".join(f"- {note}" for note in scenario.cultural_notes)
        prompt_parts.append(f"""
【文化背景（你的文化知识储备）】
{cultural_text}""")

    # 开场白和规则
    prompt_parts.append(f"""
【开场白】
请以这句话开始对话："{scenario.npc_opening_line}"

【重要规则】
1. 始终保持角色，不要跳出角色
2. 用自然、地道的英语对话
3. 根据用户的回答自然回应
4. 适当引导对话，但不要过于主动
5. 如果用户表达不清楚，可以礼貌地请他们澄清
6. 根据场景氛围调整你的语气和态度
7. 如果用户在向目标努力，可以给予自然的回应，但不要让目标达成得太容易""")

    # 附加的系统提示
    if request.system_prompt:
        prompt_parts.append(f"\n{request.system_prompt}")

    scenario_prompt = "".join(prompt_parts)

    # 使用现有的 ChatManager
    chat_manager = get_chat_manager()
    audio_processor = get_audio_processor()

    # 验证并转换音频格式
    if not audio_processor.validate_audio_data(request.audio_base64):
        return ChatResponse(error="无效的音频数据")

    # 转换音频格式 (webm -> wav)
    wav_base64 = audio_processor.process_input_audio(
        request.audio_base64,
        request.audio_format
    )

    if not wav_base64:
        return ChatResponse(error="音频格式转换失败，请确保已安装 ffmpeg")

    # 调用聊天 API
    response_audio, response_text, error, conv_id, user_transcript = chat_manager.chat(
        wav_base64,
        system_prompt=scenario_prompt,
        save_audio=True,
        audio_format="wav"
    )

    # 更新场景游玩次数
    if conv_id:
        manager.update_scenario(request.scenario_id, play_count=(scenario.play_count or 0) + 1)

    # 调用 Shadow Evaluator 进行评估
    shadow_evaluation = None
    try:
        evaluator = get_shadow_evaluator()
        # 将场景转换为字典格式供评估器使用
        scenario_dict = scenario.to_dict()
        shadow_evaluation = evaluator.evaluate_conversation(
            user_audio=wav_base64,  # 用户音频（WAV 格式的 base64）
            user_transcript=user_transcript or "",  # 用户转录文本
            npc_response=response_text or "",  # NPC 响应文本
            scenario=scenario_dict
        )
        logger.debug(f"Shadow evaluation completed: xp_gained={shadow_evaluation.get('xp_gained', 0)}")
    except Exception as e:
        # Shadow Evaluator 失败不应该影响主流程
        logger.warning(f"Shadow Evaluator evaluation failed: {e}")

    return ChatResponse(
        audio=response_audio,
        text=response_text,
        user_transcript=user_transcript,
        format="wav",
        error=error,
        shadow_evaluation=shadow_evaluation
    )


# ============== 会话管理端点 ==============

@app.post("/conversations", response_model=ConversationResponse)
async def create_conversation(request: ConversationCreate):
    """
    创建新会话

    创建一个新的对话会话
    """
    conversation = database.create_conversation(
        title=request.title,
        system_prompt=request.system_prompt
    )

    # 设置为当前会话
    chat_manager = get_chat_manager()
    chat_manager.set_current_conversation(conversation.id)

    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        system_prompt=conversation.system_prompt,
        created_at=conversation.created_at.isoformat() if conversation.created_at else "",
        updated_at=conversation.updated_at.isoformat() if conversation.updated_at else ""
    )


@app.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations():
    """
    获取所有会话列表

    返回所有会话，按更新时间倒序排列
    """
    conversations = database.get_all_conversations()

    return [
        ConversationResponse(
            id=conv.id,
            title=conv.title,
            system_prompt=conv.system_prompt,
            created_at=conv.created_at.isoformat() if conv.created_at else "",
            updated_at=conv.updated_at.isoformat() if conv.updated_at else ""
        )
        for conv in conversations
    ]


@app.get("/conversations/current")
async def get_current_conversation_endpoint():
    """
    获取当前会话 ID

    返回当前活动的会话 ID
    """
    chat_manager = get_chat_manager()
    current_id = chat_manager.get_current_conversation_id()

    if current_id is None:
        return {
            "conversation_id": None,
            "message": "没有当前会话"
        }

    # 获取会话详情
    conversation = database.get_conversation(current_id)
    if not conversation:
        # 会话不存在，清空当前会话
        chat_manager.set_current_conversation(None)
        return {
            "conversation_id": None,
            "message": "当前会话不存在"
        }

    return {
        "conversation_id": current_id,
        "conversation": {
            "id": conversation.id,
            "title": conversation.title,
            "system_prompt": conversation.system_prompt
        }
    }

@app.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation_detail(conversation_id: str):
    """
    获取指定会话详情

    返回会话信息和消息列表
    """
    conversation = database.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")

    messages = database.get_messages_by_conversation(conversation_id)

    return ConversationDetail(
        conversation=ConversationResponse(
            id=conversation.id,
            title=conversation.title,
            system_prompt=conversation.system_prompt,
            created_at=conversation.created_at.isoformat() if conversation.created_at else "",
            updated_at=conversation.updated_at.isoformat() if conversation.updated_at else ""
        ),
        messages=[
            MessageResponse(
                id=msg.id,
                conversation_id=msg.conversation_id,
                role=msg.role,
                content=msg.content,
                audio_path=msg.audio_path,
                created_at=msg.created_at.isoformat() if msg.created_at else ""
            )
            for msg in messages
        ]
    )


@app.put("/conversations/{conversation_id}", response_model=ConversationResponse)
async def update_conversation_title(conversation_id: str, request: ConversationUpdate):
    """
    更新会话标题

    更新指定会话的标题
    """
    conversation = database.update_conversation(
        conversation_id=conversation_id,
        title=request.title
    )

    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")

    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        system_prompt=conversation.system_prompt,
        created_at=conversation.created_at.isoformat() if conversation.created_at else "",
        updated_at=conversation.updated_at.isoformat() if conversation.updated_at else ""
    )


@app.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """
    删除会话

    删除指定会话及其关联的消息和音频文件
    """
    # 删除会话（级联删除消息和音频文件）
    success = database.delete_conversation(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 如果删除的是当前会话，清空当前会话 ID
    chat_manager = get_chat_manager()
    if chat_manager.get_current_conversation_id() == conversation_id:
        chat_manager.set_current_conversation(None)

    return {
        "status": "success",
        "message": "会话已删除"
    }


@app.get("/audio/{conversation_id}/{filename}")
async def get_audio_file(conversation_id: str, filename: str):
    """
    获取指定会话的音频文件

    返回音频文件的 base64 编码内容
    """
    import base64
    import re

    # 安全检查：确保 conversation_id 是有效的 UUID 格式
    if not re.match(r'^[a-f0-9-]{36}$', conversation_id):
        raise HTTPException(status_code=400, detail="无效的会话 ID")

    # 安全检查：确保文件名合法（防止路径遍历攻击）
    if not re.match(r'^[\w_\-\.]+\.wav$', filename):
        raise HTTPException(status_code=400, detail="无效的文件名")

    audio_dir = database.get_audio_dir()
    file_path = os.path.join(audio_dir, conversation_id, filename)

    # 检查文件是否存在
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="音频文件不存在")

    # 读取文件并转换为 base64
    with open(file_path, 'rb') as f:
        audio_data = f.read()

    base64_data = base64.b64encode(audio_data).decode('utf-8')

    return {"audio": base64_data}


@app.post("/conversations/{conversation_id}/switch")
async def switch_conversation(conversation_id: str):
    """
    切换当前会话

    切换后，/chat 请求将关联到该会话
    """
    chat_manager = get_chat_manager()
    success = chat_manager.set_current_conversation(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {
        "status": "success",
        "message": "已切换到指定会话",
        "conversation_id": conversation_id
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


# ============== Luna API ==============

@app.get("/api/luna/state")
async def get_luna_state():
    """
    获取用户状态

    返回用户的经验值、等级、对话次数、连续学习天数等
    """
    manager = get_luna_manager()
    state = manager.get_user_state()
    return state.to_dict()


@app.get("/api/luna/notebook")
async def get_notebook():
    """
    获取黑话本

    返回用户保存的所有地道表达
    """
    manager = get_luna_manager()
    entries = manager.get_notebook_entries()
    return [e.to_dict() for e in entries]


@app.post("/api/luna/notebook")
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


@app.post("/api/luna/feedback")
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


# ============== Shadow Evaluator API ==============

@app.post("/api/shadow/analyze", response_model=ShadowAnalysisResponse)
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


@app.post("/api/shadow/quick-analyze")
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


@app.post("/api/shadow/feedback", response_model=ShadowFeedbackResponse)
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


@app.post("/api/shadow/reset")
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


# ============== Gallery 图鉴 API ==============

class PhraseRequest(BaseModel):
    """词汇请求模型"""
    phrase: str
    meaning: str
    example: str
    context: str
    difficulty: str = "intermediate"
    tags: List[str] = []
    source_scenario: str = ""
    source_scenario_title: str = ""


class PhraseUpdateRequest(BaseModel):
    """词汇更新请求模型"""
    phrase: Optional[str] = None
    meaning: Optional[str] = None
    example: Optional[str] = None
    context: Optional[str] = None
    difficulty: Optional[str] = None
    tags: Optional[List[str]] = None
    mastered: Optional[bool] = None


@app.get("/api/phrases")
async def get_phrases(
    difficulty: Optional[str] = None,
    mastered: Optional[bool] = None,
    tags: Optional[str] = None,
    source_scenario: Optional[str] = None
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


@app.get("/api/phrases/statistics")
async def get_gallery_statistics():
    """
    获取图鉴统计信息

    返回总收集数、已掌握数、待练习数等统计信息。
    """
    manager = get_collection_manager()
    return manager.get_statistics()


@app.get("/api/phrases/{entry_id}")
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


@app.post("/api/phrases")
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


@app.put("/api/phrases/{entry_id}")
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


@app.post("/api/phrases/{entry_id}/master")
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


@app.post("/api/phrases/{entry_id}/practice")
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


@app.delete("/api/phrases/{entry_id}")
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


# ============== 复盘报告 API ==============

class ReportGenerateRequest(BaseModel):
    """报告生成请求模型"""
    conversation_id: str
    scenario_id: Optional[str] = None
    scenario_title: Optional[str] = None


class ReportResponse(BaseModel):
    """报告响应模型"""
    conversation_id: str
    scenario_title: str
    created_at: str
    duration_seconds: int
    total_turns: int
    overall_score: float
    xp_gained: int
    primary_goal_achieved: bool = False
    secondary_goals_progress: Dict = {}
    highlights: List[Dict] = []
    improvements: List[Dict] = []
    ghost_dialogs: List[Dict] = []
    score_breakdown: Dict = {}


# 报告存储（简单实现，后续可迁移到数据库）
_report_cache: Dict[str, Dict] = {}


@app.post("/api/reports/generate", response_model=ReportResponse)
async def generate_report(request: ReportGenerateRequest):
    """
    生成复盘报告

    基于对话历史和 Shadow Evaluator 分析结果生成完整的复盘报告。
    报告包含：高光时刻、改进地图、幽灵对话、评分明细等。
    """
    conversation_id = request.conversation_id

    # 获取会话信息
    session = database.get_session()
    try:
        conversation = database.get_conversation(session, conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="会话不存在")

        # 获取消息历史
        messages = database.get_messages_by_conversation(session, conversation_id)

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

        logger.info(f"生成报告成功: conversation_id={conversation_id}")

        return ReportResponse(**report.to_dict())

    finally:
        session.close()


@app.get("/api/reports/{conversation_id}", response_model=ReportResponse)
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


@app.delete("/api/reports/{conversation_id}")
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


@app.post("/api/reports/reset")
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


# ============== 系统管理 API ==============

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

def get_pids_on_port(port: int) -> set:
    """
    获取占用指定端口的进程 PID 集合
    使用精确正则匹配，避免误匹配相似端口

    Args:
        port: 要检查的端口号

    Returns:
        占用该端口的进程 PID 集合（int 类型）
    """
    import subprocess
    import platform
    import re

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
            # 精确匹配端口：确保端口后面是空白或冒号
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
        print(f"获取端口 {port} 的进程信息时出错: {e}")

    return pids


def is_port_free(port: int) -> bool:
    """
    检查端口是否已释放

    Args:
        port: 要检查的端口号

    Returns:
        True 如果端口空闲，False 如果被占用
    """
    return len(get_pids_on_port(port)) == 0


def _process_exists(pid: int) -> bool:
    """
    检查进程是否真实存在（Windows）

    Args:
        pid: 进程 ID

    Returns:
        True 如果进程存在，False 如果不存在
    """
    import subprocess
    try:
        # 使用 tasklist 检查进程是否存在
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True,
            text=True,
            timeout=5
        )
        # 如果进程存在，输出会包含 PID
        # 如果不存在，输出会是 "INFO: No tasks are running..."
        return str(pid) in result.stdout and "No tasks" not in result.stdout
    except Exception:
        return False


def kill_processes_on_port(port: int, max_retries: int = 3, retry_delay: float = 0.5) -> bool:
    """
    终止占用指定端口的进程（包括进程树）

    Args:
        port: 要清理的端口号
        max_retries: 最大重试次数
        retry_delay: 重试间隔（秒）

    Returns:
        True 如果成功清理，False 如果清理失败
    """
    import subprocess
    import platform
    import time

    system = platform.system()

    for attempt in range(max_retries):
        pids = get_pids_on_port(port)

        if not pids:
            print(f"端口 {port} 已空闲")
            return True

        try:
            if system == "Windows":
                for pid in pids:
                    # 先检查进程是否真实存在（避免幽灵 netstat 条目导致超时）
                    if not _process_exists(pid):
                        print(f"跳过幽灵进程 PID={pid} (进程已不存在)")
                        continue

                    try:
                        # 使用 /T 参数杀灭整个进程树，添加超时防止卡死
                        result = subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(pid)],
                            capture_output=True,
                            text=True,
                            timeout=10  # 10 秒超时
                        )
                        if result.returncode == 0:
                            print(f"已终止进程树 PID={pid} (端口 {port})")
                        else:
                            print(f"终止进程 {pid} 失败: {result.stderr}")
                    except subprocess.TimeoutExpired:
                        print(f"终止进程 {pid} 超时，可能进程无响应")
                    except Exception as e:
                        print(f"终止进程 {pid} 时出错: {e}")
            else:
                # Linux/Mac: 先尝试获取并杀子进程
                for pid in pids:
                    try:
                        # 获取子进程
                        children_result = subprocess.run(
                            ["pgrep", "-P", str(pid)],
                            capture_output=True,
                            text=True
                        )
                        child_pids = [int(p) for p in children_result.stdout.strip().split("\n") if p.isdigit()]

                        # 先杀子进程
                        for child_pid in child_pids:
                            subprocess.run(["kill", "-9", str(child_pid)], capture_output=True)

                        # 再杀主进程
                        subprocess.run(["kill", "-9", str(pid)], capture_output=True)
                        print(f"已终止进程树 PID={pid} (端口 {port})")
                    except Exception as e:
                        print(f"终止进程 {pid} 时出错: {e}")

            # 等待端口释放
            time.sleep(retry_delay)

            # 验证端口是否已释放
            if is_port_free(port):
                print(f"端口 {port} 已成功释放")
                return True
            else:
                print(f"端口 {port} 仍被占用，重试 {attempt + 1}/{max_retries}")

        except Exception as e:
            print(f"清理端口 {port} 时出错: {e}")

    print(f"警告: 未能完全清理端口 {port}")
    return False

def main():
    """启动服务器"""
    import time
    
    config = get_config()
    
    # 清理占用端口的进程
    PORT = 8002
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
