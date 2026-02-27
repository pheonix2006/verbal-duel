"""场景 API 路由"""

from fastapi import APIRouter, HTTPException

from ..models import (
    ChatResponse, ScenarioGenerateRequest, ScenarioChatRequest, ScenarioSaveRequest
)
from ..services import (
    get_scenario_manager, ScenarioGenerator, get_chat_manager,
    get_audio_processor, get_shadow_evaluator, Scenario
)
from ..core import get_config

router = APIRouter()

# 场景生成器单例
_scenario_generator: ScenarioGenerator = None


def get_scenario_generator_instance() -> ScenarioGenerator:
    """获取场景生成器实例（单例模式）"""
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


@router.get("/api/scenarios")
def list_scenarios():
    """列出所有场景"""
    manager = get_scenario_manager()
    scenarios = manager.list_scenarios()
    return [s.to_dict() for s in scenarios]


@router.get("/api/scenarios/{scenario_id}")
def get_scenario_endpoint(scenario_id: str):
    """获取单个场景"""
    manager = get_scenario_manager()
    scenario = manager.get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="场景不存在")
    return scenario.to_dict()


@router.post("/api/scenarios/generate")
def generate_scenario(request: ScenarioGenerateRequest):
    """生成新场景（不自动保存）"""
    try:
        generator = get_scenario_generator_instance()

        scenario = generator.generate(
            user_preference=request.preference,
            difficulty=request.difficulty,
            scenario_type=request.scenario_type
        )
        # 不再自动保存，只返回场景数据
        return scenario.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/api/scenarios/{scenario_id}")
def delete_scenario_endpoint(scenario_id: str):
    """删除场景"""
    manager = get_scenario_manager()
    success = manager.delete_scenario(scenario_id)
    if not success:
        raise HTTPException(status_code=404, detail="场景不存在")
    return {"success": True}


@router.post("/api/scenarios/save")
def save_scenario(request: ScenarioSaveRequest):
    """保存场景到场景库

    允许前端手动保存场景。如果场景已存在，将覆盖原有数据。
    """
    manager = get_scenario_manager()

    # 从请求数据创建 Scenario 对象
    scenario = Scenario(**request.model_dump())

    # 保存到场景库（如果已存在则覆盖）
    manager.save_scenario(scenario)

    return {"success": True, "scenario_id": scenario.scenario_id}


@router.post("/api/scenario-chat")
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
        from ..services import normalize_secondary_goals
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
    except Exception as e:
        # Shadow Evaluator 失败不应该影响主流程
        pass

    return ChatResponse(
        audio=response_audio,
        text=response_text,
        user_transcript=user_transcript,
        format="wav",
        error=error,
        shadow_evaluation=shadow_evaluation
    )
