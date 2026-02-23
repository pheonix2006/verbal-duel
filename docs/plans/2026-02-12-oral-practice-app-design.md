# 口语练习应用设计文档

> 版本: 1.0.0
> 日期: 2026-02-12
> 状态: 设计完成，待实现

---

## 一、产品概述

### 1.1 核心理念

一款基于"抽卡 + 对抗场景"的英语口语练习应用，通过游戏化的任务系统和沉浸式的角色扮演体验，帮助用户在真实场景中提升口语能力。

### 1.2 核心体验流程

```
抽卡大厅 → 任务简报(情报解密) → 对话战场 → 复盘基地
                ↑                      ↓
              图鉴馆 ← ← ← ← ← ← ← ← ←
```

---

## 二、Agent 架构

### 2.1 Agent 分布

| Agent | 职责 | 触发时机 | 特点 |
|-------|------|----------|------|
| **Scenario Generator** | 生成场景（抽卡） | 用户点击抽卡 | 混合模式：场景库 + 用户偏好 |
| **Role-play Agent** | 扮演对话中的 NPC | 对话进行中 | 有隐藏动机和个性 |
| **Luna (Helper)** | 通讯官/助手 | 全程陪伴 + 用户召唤 | 上帝视角，长期记忆，站在用户这边 |
| **Shadow Evaluator** | 静默监测 | 对话全程后台 | 收集"光点"，不打扰沉浸感 |
| **Report Generator** | 生成赛后复盘报告 | 对话结束时 | 幽灵对白 + 改进地图 |

### 2.2 Luna 的特殊地位

Luna 是用户的固定通讯官（类似 Jarvis/Cortana），她：
- 拥有场景 JSON 的完整 Schema，知道 NPC 的隐藏动机
- 能实时读取 Shadow Evaluator 的分析流
- 可以调取用户的"个人黑话本"和"历史错题库"
- 负责在用户召唤时"暂停"对话，拉开现实与戏里的帷幕
- 记得用户的历史表现，能说出："嘿，上次在咖啡馆你好像也卡在了这个表达上"

---

## 三、目标系统

### 3.1 三层目标设计

| 层级 | 作用 | 示例 |
|------|------|------|
| **主要目标** | 推动剧情，给动机 | "说服店长退款" |
| **次要挑战** | 磨练技能（用词、语法、语气） | "使用至少3次委婉表达"、"避免填充词" |
| **隐藏目标** | 增加重玩价值 | "让严肃的 AI 官员笑出来" |

### 3.2 目标验证机制

目标验证采用**多模态分析**，而非简单的关键词匹配：

- **语义模式匹配**：检测 hedging + disagreement 等复杂语言模式
- **音频特征分析**：停顿时长、填充音概率、音调变化
- **NPC 响应反推**：通过 NPC 的反应判断用户是否成功（如 NPC 笑了 = 幽默目标达成）
- **LLM 语义验证**：对于复杂目标，使用 LLM 进行最终判定

---

## 四、评价系统

### 4.1 实时反馈（HUD 式）

- **静默监测**：Shadow Evaluator 始终在后台运行
- **微光提示**：
  - 正向：用了一个非常地道的词 → "Native-like Choice! +10" 小气泡
  - 纠错：严重语法卡顿 → 悄悄更新 "Cheat Sheet"，把正确表达放上去
- **Cheat Sheet**：隐性纠错，让用户自己发现，不打断对话流

### 4.2 赛后复盘

- **高光时刻**：展示用户表现最好的片段
- **改进地图**：基于全程数据的问题分析
- **幽灵对白**：针对表现不好的地方，生成"平行时空里的完美对白"
- **私人追问**：可以指着具体句子追问 Luna 更好的表达方式

### 4.3 深度分析维度

- **情绪曲线**：分析在哪一秒最紧张（停顿最久），在哪一秒最自信
- **社交距离感知**：语气是否符合场景设定的社交距离
- **语义目标 vs 形式目标分离**：既能说"你拿到了退款"，也能指出"但你的语气听起来像是在抢劫"

---

## 五、背景知识补充系统

### 5.1 任务简报（Mission Briefing）

抽卡后的等待动画（Loading 界面）设计为**"情报解密"**：

- **关键词补给包（Vocab Booster）**：展示 3-5 个场景相关词汇
- **深度解密**：用户可点击"深度查看"，启动 RAG 助手询问场景背景
- **包装**：多轮对话被包装成"向接头人询问情报"

### 5.2 场外援助（Tactical Support）

- **静默唤醒词**：用户说出 "Help me out here" 或 "What does [Concept] mean?"
- **系统行为**：暂停主 Role-play Agent，切换到 Helper Agent
- **UI 表现**：画面边缘出现"全息通讯器"动画
- **引导式教学**：Luna 解释后说"现在，你试着用这个词对那个 AI 角色说一遍？"

### 5.3 知识固化（Loot & Skill Tree）

- **错题关联**：评价报告中直接关联到背景知识
- **私人追问**：对话结束后，Luna 拥有全场记忆（上帝视角），可进行深度复盘
- **黑话手册**：用户学到的地道表达被收集进图鉴系统

---

## 六、数据架构

### 6.1 MVP 数据底座（A+ 方案）

| 数据项 | 实现难度 | 核心价值 | 优先级 |
|--------|----------|----------|--------|
| 场景 JSON | 低 | 决定对话质量 | **必须** |
| 对话 Trace | 中 | 评价的基础 | **必须** |
| Luna 向量记忆 | 中 | Luna 的灵魂 | **优先** |

### 6.2 隐藏数据（用于产品优化）

| 数据项 | 用途 |
|--------|------|
| 挫败感热力图 | 记录用户长时间停顿、唤醒 Luna 频率最高的时刻，用于优化场景生成 |
| 影子用户画像 | 记录用户的"口语风格"（直觉型 vs 学术型），用于个性化场景推荐 |
| 场景版本号 | 每个场景带上 Prompt 版本号，保证数据一致性 |

### 6.3 第二/三阶段数据

| 数据项 | 阶段 | 价值 |
|--------|------|------|
| 黑话手册/图鉴 | 第二阶段 | 长线留存 |
| 成就/勋章系统 | 第三阶段 | 社交激励 |

---

## 七、UI 架构

### 7.1 页面结构

```
┌─────────────────────────────────────────────────────┐
│  主导航                                              │
├─────────────┬─────────────┬─────────────┬───────────┤
│  抽卡大厅   │  对话战场   │  复盘基地   │  图鉴馆   │
│  (Lobby)    │  (Arena)    │  (Review)   │ (Gallery) │
└─────────────┴─────────────┴─────────────┴───────────┘
```

### 7.2 混合模式（C 方案）

- **对话战场**：全屏沉浸式体验
  - Luna Overlay（全息层）：透明覆盖层，唤醒时背景模糊
  - HUD 微光：待在屏幕边缘，仅在触发时闪烁

- **抽卡大厅 & 图鉴馆**：标准信息流/卡片式布局

- **复盘基地**：交互式文档
  - 点击某句对白，拉取出当时的上下文和改进建议

### 7.3 叙事化加载

消除页面跳转割裂感的"情报解密"转场：

> 当用户点击"开始任务"时，UI 进入半透明转场动画。
> Luna 语音："正在接入卫星信号... 正在伪装身份... 目的地：赛博朋克酒吧。祝你好运，长官。"
>
> 本质：这段时间前端在进行 Agent 初始化（拉取 RAG 背景、生成场景 JSON、预热 TTS 引擎）。

### 7.4 边界体验细节

- **禅定模式**：一键关闭所有 HUD 和 Luna 提示，模拟真实考试
- **实时音量感应**：Luna 全息头像做出"侧耳倾听"微表情，提示调整设备
- **场景记忆缝合**：点击曾经玩过的场景，Luna 提供选项："继续上次未完成的对话，还是开启平行时空？"

---

## 八、场景定义协议（Scenario JSON Schema）

### 8.1 完整 Schema

```json
{
  "$schema": "scenario-definition-protocol-v1",

  "meta": {
    "scenario_id": "uuid-v4",
    "version": "1.0.0",
    "generator_prompt_version": "v1.2.0",
    "created_at": "2025-02-12T10:30:00Z",
    "difficulty_tier": "intermediate",
    "estimated_duration_minutes": 8,
    "tags": ["business", "negotiation", "formal"],
    "user_rating": 4.5,
    "play_count": 23
  },

  "scene": {
    "title": "The Impossible Refund",
    "setting": "A high-end electronics store in London, 15 minutes before closing time.",
    "atmosphere": "Tense but professional. The store manager is tired after a long day.",
    "world_context": {
      "cultural_notes": [
        "British customer service tends to be polite but firm",
        "Direct confrontation is avoided; complaints are often understated"
      ],
      "key_concepts": [
        "Consumer rights in the UK",
        "Store policy vs legal requirements"
      ]
    }
  },

  "npc": {
    "name": "Margaret Chen",
    "role": "Store Manager",
    "personality_traits": ["professional", "slightly impatient", "rule-follower"],
    "hidden_motive": "She's actually worried about her performance review next week and can't afford any customer complaints to corporate.",
    "speech_style": "British English, formal but with occasional sighs, uses phrases like 'I'm afraid that...' and 'Unfortunately...'",
    "opening_line": "Good evening, sir. I understand you have a concern about your purchase?"
  },

  "player": {
    "role": "A frustrated customer",
    "background": "You bought a £800 laptop 3 days ago. It has been crashing randomly. You've already spent 2 hours on the phone with tech support who couldn't help.",
    "inventory": ["Receipt", "The laptop in question", "A printed copy of consumer rights you found online"],
    "constraints": ["You need to catch a flight in 2 hours", "You're already stressed from a bad week"]
  },

  "objectives": {
    "primary": {
      "description": "Get a full refund for the laptop",
      "success_criteria": "NPC agrees to process refund",
      "semantic_triggers": ["refund", "money back", "return", "cancel"],
      "evaluation_hint": {
        "logic": "Check if NPC's final response contains agreement language (e.g., 'I'll process that for you', 'Let me get the paperwork')",
        "fallback_check": "If unclear, analyze conversation ending sentiment: did the interaction resolve positively?"
      }
    },
    "secondary": [
      {
        "id": "polite_persistence",
        "description": "Use at least 3 polite persistence phrases",
        "examples": [
          "I understand your position, but...",
          "Is there perhaps a manager I could speak with?",
          "I would really appreciate if you could..."
        ],
        "evaluation_hint": {
          "logic": "Detect hedging + disagreement pattern: user expresses contrary position while using softening devices (modals, hedges, indirect requests)",
          "semantic_patterns": [
            "modal_verb + disagreement (would, could, might + but/however/unfortunately)",
            "acknowledgment + pivot (I understand/see + but/however)",
            "indirect_request (I was wondering if... / Would it be possible to...)"
          ],
          "min_occurrences": 3,
          "llm_verify": true
        },
        "reward_text": "Diplomatic Warrior +20 XP"
      },
      {
        "id": "no_filler_words",
        "description": "Avoid filler words (um, uh, like, you know)",
        "evaluation_hint": {
          "logic": "Audio analysis: detect pauses filled with non-lexical sounds. Transcription analysis: flag 'um', 'uh', 'like' used as filler.",
          "detection_method": "hybrid",
          "tolerance_threshold": 2,
          "audio_features": ["pause_duration_ms", "filler_sound_probability"]
        },
        "penalty_text": "Clarity penalty if failed"
      }
    ],
    "hidden": {
      "description": "Make Margaret smile or laugh",
      "evaluation_hint": {
        "logic": "Analyze NPC response for positive emotional markers: laughter indicators, smiling descriptions, warm tone shift",
        "npc_response_triggers": ["*chuckles*", "*smiles*", "*laughs*", "That's actually funny", "You got me there"],
        "sentiment_shift": "positive",
        "llm_verify": true
      },
      "trigger": "Emotional connection detected",
      "reward_text": "Human Connection +30 XP"
    }
  },

  "vocab_booster": {
    "essential": [
      {"word": "entitled", "meaning": "having a right to something", "example": "I'm entitled to a refund under consumer law."},
      {"word": "discretion", "meaning": "the freedom to decide", "example": "I understand it's at your discretion..."}
    ],
    "advanced": [
      {"phrase": "faulty goods", "context": "Legal term for defective products"},
      {"phrase": "statutory rights", "context": "Rights protected by law, not store policy"}
    ],
    "cultural_expressions": [
      {"phrase": "I'm not being funny, but...", "usage": "British way to soften a complaint"},
      {"phrase": "It's a bit disappointing", "usage": "British understatement for 'this is terrible'"}
    ]
  },

  "luna_briefing": {
    "hook": "Alright, listen up. This Margaret has been dealing with angry customers all day. She's not the enemy—she's just following orders. Your mission: get that refund without making her day worse. Trust me, charm opens more doors than shouting.",
    "tips": [
      "Start with empathy—acknowledge she's probably had a long day",
      "Reference your rights, but don't wave them in her face",
      "If she mentions policy, ask about exceptions 'just this once'"
    ]
  },

  "twist_events": [
    {
      "trigger_round": 4,
      "probability": 0.3,
      "event": {
        "type": "npc_reveal",
        "description": "Margaret reveals she might lose her job if she processes too many refunds",
        "npc_line": "Look... between you and me, I've already had two customer complaints this month. One more and..."
      }
    }
  ],

  "evaluation_rubric": {
    "grammar_weight": 0.2,
    "vocabulary_weight": 0.2,
    "social_appropriateness_weight": 0.3,
    "goal_achievement_weight": 0.3,
    "custom_metrics": {
      "politeness_score": "Based on use of modals and hedging",
      "persistence_score": "Ability to stay on topic without being aggressive"
    }
  }
}
```

### 8.2 Schema 字段说明

| 顶层字段 | 用途 | 谁读取 |
|---------|------|--------|
| `meta` | 版本控制、统计 | 系统、Luna |
| `scene` | 场景氛围、文化背景 | Luna、Helper |
| `npc` | AI 角色扮演指令 | Role-play Agent |
| `player` | 用户背景、约束 | Luna briefing |
| `objectives` | 多层目标定义 | Shadow Evaluator |
| `vocab_booster` | 任务简报词汇包 | Loading 界面 |
| `luna_briefing` | Luna 的开场白 | Luna Agent |
| `twist_events` | 中途随机事件 | Role-play Agent |
| `evaluation_rubric` | 评价权重 | Report Generator |

### 8.3 evaluation_hint 字段规范

| 子字段 | 类型 | 说明 |
|--------|------|------|
| `logic` | string | 给 LLM 的自然语言判定逻辑描述 |
| `semantic_patterns` | array | 语义模式列表（用于向量匹配或 LLM 验证） |
| `detection_method` | enum | `audio` / `text` / `hybrid` / `llm_verify` |
| `min_occurrences` | int | 最小触发次数（针对计数型目标） |
| `tolerance_threshold` | int | 容错阈值（比如允许 2 次填充词） |
| `npc_response_triggers` | array | 通过 NPC 响应反推用户成功的触发词 |
| `sentiment_shift` | enum | `positive` / `negative` / `neutral`（情绪变化检测） |
| `audio_features` | array | 需要分析的音频特征（停顿时长、填充音概率等） |

---

## 九、评价系统工作流

```
┌─────────────────────────────────────────────────────────────────┐
│                    Shadow Evaluator Pipeline                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  用户音频 ──┬──► ASR 转文字 ──► 文本分析 ──┐                      │
│             │                              │                     │
│             └──► 音频特征提取 ────────────┼──► 混合判定引擎       │
│                   (停顿/音调/语速)        │       │              │
│                                           │       ▼              │
│  场景 JSON ──────────────────────────────┴──► 目标匹配器 ──► 光点 │
│         (evaluation_hint)                         输出          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 十、实现路线图

### Phase 1: MVP 核心流程
- [ ] 场景生成器（Scenario Generator）
- [ ] 基础 Role-play Agent
- [ ] 简单的对话界面
- [ ] 场景 JSON 存储

### Phase 2: 评价系统
- [ ] Shadow Evaluator 基础版
- [ ] 复盘报告生成
- [ ] Luna 基础交互

### Phase 3: 沉浸体验
- [ ] HUD 微光提示
- [ ] 叙事化加载
- [ ] 背景/文化知识补充

### Phase 4: 长期价值
- [ ] Luna 向量记忆（RAG）
- [ ] 黑话手册图鉴
- [ ] 成就系统

---

## 十一、技术选型建议

| 模块 | 建议 | 理由 |
|------|------|------|
| 向量数据库 | Milvus / Chroma | 开源、易部署 |
| LLM | OpenRouter (OpenAI 兼容) | 已有基础设施 |
| ASR | Whisper (OpenAI) | 已有 transcribe 能力 |
| 前端框架 | 现有原生 JS + 组件化 | 已有基础设施 |
| 状态管理 | 简单的状态机 | 避免过度工程 |

---

*文档结束*
