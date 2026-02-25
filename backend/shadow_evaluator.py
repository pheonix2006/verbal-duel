"""Shadow Evaluator 静默监测系统

作为"后台评价系统"的核心，在对话全程静默运行，
不打扰用户的沉浸感，同时收集分析数据。

主要组件：
- AudioAnalyzer: 音频特征提取
- TextAnalyzer: 文本分析
- ObjectiveTracker: 目标追踪
- ShadowEvaluator: 主评估器
"""
import re
import logging
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any

from backend.scenario import normalize_secondary_goals


logger = logging.getLogger(__name__)


# ============== 数据类定义 ==============

@dataclass
class AudioFeatures:
    """音频特征数据类"""
    pause_duration_ms: float = 0.0  # 平均停顿时长
    speech_rate_wpm: float = 0.0  # 语速（每分钟词数）
    filler_probability: float = 0.0  # 填充音概率
    pitch_variance: float = 0.0  # 音调变化
    volume_changes: int = 0  # 音量变化次数

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)


@dataclass
class TextAnalysis:
    """文本分析结果数据类"""
    grammar_score: float = 0.0  # 语法分数 (0.0 - 1.0)
    complexity_level: str = "simple"  # simple/intermediate/advanced
    native_expressions: List[str] = field(default_factory=list)  # 检测到的地道表达
    politeness_level: str = "neutral"  # formal/neutral/casual

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)


@dataclass
class ObjectiveStatus:
    """目标状态数据类"""
    objective_id: str = ""
    description: str = ""
    achieved: bool = False
    progress: float = 0.0  # 0.0 - 1.0
    evidence: str = ""  # 达成证据

    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)


# ============== AudioAnalyzer 音频分析器 ==============

class AudioAnalyzer:
    """音频特征分析器

    分析音频数据提取特征：
    - 停顿模式
    - 语速
    - 填充音概率
    - 音调变化
    - 音量变化
    """

    # WAV 文件头大小（44 字节标准头）
    WAV_HEADER_SIZE = 44

    # 静音阈值（基于采样值）
    SILENCE_THRESHOLD = 500

    # 最小停顿时长（毫秒）
    MIN_PAUSE_DURATION_MS = 100

    def analyze(self, audio_data: Optional[bytes]) -> AudioFeatures:
        """分析音频数据，提取特征

        Args:
            audio_data: 音频数据（WAV 格式原始字节）

        Returns:
            AudioFeatures: 音频特征
        """
        if audio_data is None or len(audio_data) == 0:
            return AudioFeatures()

        try:
            # 跳过 WAV 头部
            raw_data = audio_data[self.WAV_HEADER_SIZE:] if len(audio_data) > self.WAV_HEADER_SIZE else audio_data

            # 提取停顿模式
            pauses = self.extract_pause_pattern(audio_data)

            # 计算平均停顿时长
            avg_pause = sum(pauses) / len(pauses) if pauses else 0.0

            # 检测填充音概率
            filler_prob = self.detect_fillers(audio_data)

            # 计算音量变化次数
            volume_changes = self._count_volume_changes(raw_data)

            # 估算语速（基于数据量和停顿）
            # 这是一个简化估算，实际需要 ASR 数据
            speech_rate = self._estimate_speech_rate(raw_data, avg_pause)

            return AudioFeatures(
                pause_duration_ms=avg_pause,
                speech_rate_wpm=speech_rate,
                filler_probability=filler_prob,
                pitch_variance=self._estimate_pitch_variance(raw_data),
                volume_changes=volume_changes
            )
        except Exception as e:
            logger.warning(f"音频分析失败: {e}")
            return AudioFeatures()

    def extract_pause_pattern(self, audio_data: Optional[bytes]) -> List[float]:
        """提取停顿模式

        识别音频中的静音段并计算停顿时长

        Args:
            audio_data: 音频数据

        Returns:
            List[float]: 停顿时长列表（毫秒）
        """
        if audio_data is None or len(audio_data) <= self.WAV_HEADER_SIZE:
            return []

        pauses = []
        raw_data = audio_data[self.WAV_HEADER_SIZE:]

        # 将字节转换为 16 位采样值
        samples = []
        for i in range(0, len(raw_data) - 1, 2):
            sample = int.from_bytes(raw_data[i:i+2], byteorder='little', signed=True)
            samples.append(abs(sample))

        if not samples:
            return []

        # 检测静音段
        in_silence = False
        silence_start = 0

        # 假设 16kHz 采样率
        sample_rate = 16000
        ms_per_sample = 1000 / sample_rate

        for i, sample in enumerate(samples):
            is_silent = sample < self.SILENCE_THRESHOLD

            if is_silent and not in_silence:
                # 开始静音段
                in_silence = True
                silence_start = i
            elif not is_silent and in_silence:
                # 结束静音段
                silence_duration_ms = (i - silence_start) * ms_per_sample
                if silence_duration_ms >= self.MIN_PAUSE_DURATION_MS:
                    pauses.append(silence_duration_ms)
                in_silence = False

        return pauses

    def detect_fillers(self, audio_data: Optional[bytes]) -> float:
        """检测填充音概率

        分析音频特征来估算填充音概率
        注意：这只是一个基于音频特征的估算，准确检测需要 ASR

        Args:
            audio_data: 音频数据

        Returns:
            float: 填充音概率 (0.0 - 1.0)
        """
        if audio_data is None or len(audio_data) <= self.WAV_HEADER_SIZE:
            return 0.0

        # 简化实现：基于短停顿数量估算
        pauses = self.extract_pause_pattern(audio_data)

        if not pauses:
            return 0.0

        # 短停顿（100-300ms）可能是填充音的迹象
        short_pauses = [p for p in pauses if 100 <= p <= 300]
        medium_pauses = [p for p in pauses if 300 < p <= 500]

        # 计算概率：短停顿越多，填充音概率越高
        total_pauses = len(pauses)
        if total_pauses == 0:
            return 0.0

        # 加权计算
        filler_score = (len(short_pauses) * 0.3 + len(medium_pauses) * 0.1) / total_pauses
        return min(1.0, filler_score)

    def _count_volume_changes(self, raw_data: bytes) -> int:
        """计算音量变化次数"""
        if len(raw_data) < 100:
            return 0

        samples = []
        for i in range(0, len(raw_data) - 1, 2):
            sample = int.from_bytes(raw_data[i:i+2], byteorder='little', signed=True)
            samples.append(abs(sample))

        if not samples:
            return 0

        # 计算音量变化
        changes = 0
        avg_volume = sum(samples) / len(samples)
        threshold = avg_volume * 0.5

        prev_high = samples[0] > avg_volume
        for sample in samples[1:]:
            current_high = sample > avg_volume
            if current_high != prev_high and abs(samples[samples.index(sample)-1 if sample in samples else 0] - sample) > threshold:
                changes += 1
                prev_high = current_high

        return changes // 100  # 归一化

    def _estimate_speech_rate(self, raw_data: bytes, avg_pause_ms: float) -> float:
        """估算语速（每分钟词数）"""
        if len(raw_data) < 100:
            return 0.0

        # 假设 16kHz 采样率，16 位采样
        sample_rate = 16000
        duration_seconds = len(raw_data) / (sample_rate * 2)

        if duration_seconds == 0:
            return 0.0

        # 简化估算：基于音频数据量
        # 假设平均每个单词约 0.5 秒
        estimated_words = (duration_seconds - avg_pause_ms / 1000) / 0.5
        wpm = (estimated_words / duration_seconds) * 60

        return max(0, min(300, wpm))  # 限制在合理范围

    def _estimate_pitch_variance(self, raw_data: bytes) -> float:
        """估算音调变化"""
        if len(raw_data) < 100:
            return 0.0

        samples = []
        for i in range(0, len(raw_data) - 1, 2):
            sample = int.from_bytes(raw_data[i:i+2], byteorder='little', signed=True)
            samples.append(sample)

        if not samples:
            return 0.0

        # 计算采样值的变化作为音调变化的代理
        changes = []
        for i in range(1, len(samples)):
            changes.append(abs(samples[i] - samples[i-1]))

        if not changes:
            return 0.0

        # 计算方差
        mean_change = sum(changes) / len(changes)
        variance = sum((c - mean_change) ** 2 for c in changes) / len(changes)

        # 归一化到 0-1 范围
        return min(1.0, variance / 100000000)


# ============== TextAnalyzer 文本分析器 ==============

class TextAnalyzer:
    """文本分析器

    分析用户输入文本：
    - 语法检测
    - 复杂度评估
    - 地道表达检测
    - 礼貌程度分析
    """

    # 常见填充词
    FILLER_WORDS = {
        'um', 'uh', 'er', 'ah', 'like', 'you know', 'i mean',
        'basically', 'actually', 'literally', 'sort of', 'kind of'
    }

    # 地道英语表达模式
    NATIVE_EXPRESSIONS = [
        # 英国口语
        r"I'm not being funny,? but",
        r"It's a bit",
        r"I suppose",
        r"Cheers",
        r"Mind you",
        r"To be fair",
        r"At the end of the day",
        # 通用地道表达
        r"piece of cake",
        r"break a leg",
        r"hit the nail on the head",
        r"once in a blue moon",
        r"the ball is in your court",
        r"bite the bullet",
        r"cost an arm and a leg",
        r"no pain, no gain",
        # 委婉表达
        r"I would (really )?appreciate",
        r"Would it be possible",
        r"I was wondering if",
        r"Do you happen to know",
        r"I understand your position,? but",
        r"I see what you mean,? but",
    ]

    # 复杂句式标记
    COMPLEXITY_MARKERS = {
        'advanced': [
            r'\b(having said that|in spite of|nevertheless|nonetheless|furthermore|moreover|consequently|accordingly)\b',
            r'\bwhom\b',
            r'\bsubjunctive\b',
            r'\bwere (I|he|she|it|we|they)\b',
            r'\bhad (I|he|she|it|we|they) (known|realized|understood)\b',
        ],
        'intermediate': [
            r'\b(however|although|despite|whereas|meanwhile|therefore|thus|hence)\b',
            r'\b(which|who|whose|whom|where|when) (is|are|was|were|has|have|had)\b',
            r'\b(I|we|they) would (like|prefer|appreciate)\b',
            r'\bcould (you|we|I) possibly\b',
        ],
        'simple': [
            r'\b(and|but|so|because|if|when|then)\b',
        ]
    }

    # 语法错误模式
    GRAMMAR_ERROR_PATTERNS = [
        (r'\b(I|we|they) (has|is)\b', "Subject-verb agreement error"),
        (r'\b(he|she|it) (have|are)\b', "Subject-verb agreement error"),
        (r'\b(was|were) (I|we|they|he|she|it)\b', "Word order error in question"),
        (r'\bmore (better|worse)\b', "Double comparative"),
        (r'\b(I|he|she|it|we|they) goes\b', "Subject-verb agreement error"),
        (r'\b(I|we|you|they) (goes|does)\b', "Subject-verb agreement error"),
        (r'\b(a) (apple|orange|hour)\b', "Article error"),
        (r'\b(an) (banana|book|university)\b', "Article error"),
        (r'\bi\s+[a-z]', "Capitalization error"),
    ]

    # 礼貌程度标记
    POLITENESS_MARKERS = {
        'formal': [
            r'\b(would|could|may|might) (you|I|we)\b',
            r'\bI would (like|appreciate)\b',
            r'\bkindly\b',
            r'\brespected\b',
            r'\bfurthermore\b',
            r'\bSincerely\b',
            r'\bYours (faithfully|truly)\b',
        ],
        'casual': [
            r'\b(yeah|nah|nope|yep)\b',
            r'\bgonna\b',
            r'\bwanna\b',
            r'\bgotta\b',
            r'\bdunno\b',
            r'\bkinda\b',
            r'\bsorta\b',
            r'\b!\s*$',  # 感叹号结尾
        ]
    }

    def analyze(self, text: str) -> TextAnalysis:
        """分析文本

        Args:
            text: 用户输入文本

        Returns:
            TextAnalysis: 文本分析结果
        """
        if not text or not text.strip():
            return TextAnalysis()

        text = text.strip()

        # 检测地道表达
        native_expressions = self._detect_native_expressions(text)

        # 评估复杂度
        complexity = self._assess_complexity(text)

        # 检测语法问题
        grammar_issues = self.detect_grammar_issues(text)
        grammar_score = self._calculate_grammar_score(text, grammar_issues)

        # 检测礼貌程度
        politeness = self._detect_politeness(text)

        return TextAnalysis(
            grammar_score=grammar_score,
            complexity_level=complexity,
            native_expressions=native_expressions,
            politeness_level=politeness
        )

    def count_fillers(self, text: str) -> int:
        """统计填充词数量

        Args:
            text: 用户输入文本

        Returns:
            int: 填充词数量
        """
        if not text:
            return 0

        text_lower = text.lower()
        count = 0

        for filler in self.FILLER_WORDS:
            # 使用正则表达式匹配单词边界
            pattern = r'\b' + re.escape(filler) + r'\b'
            matches = re.findall(pattern, text_lower)
            count += len(matches)

        return count

    def detect_grammar_issues(self, text: str) -> List[str]:
        """检测语法问题

        Args:
            text: 用户输入文本

        Returns:
            List[str]: 语法问题列表
        """
        if not text:
            return []

        issues = []

        for pattern, description in self.GRAMMAR_ERROR_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                issues.append(description)

        return issues

    def _detect_native_expressions(self, text: str) -> List[str]:
        """检测地道表达"""
        found = []

        for pattern in self.NATIVE_EXPRESSIONS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                found.append(match.group())

        return found

    def _assess_complexity(self, text: str) -> str:
        """评估文本复杂度"""
        # 首先检查高级标记
        for pattern in self.COMPLEXITY_MARKERS['advanced']:
            if re.search(pattern, text, re.IGNORECASE):
                return 'advanced'

        # 检查中级标记
        intermediate_count = 0
        for pattern in self.COMPLEXITY_MARKERS['intermediate']:
            if re.search(pattern, text, re.IGNORECASE):
                intermediate_count += 1

        if intermediate_count >= 2:
            return 'intermediate'

        # 检查句子长度
        sentences = re.split(r'[.!?]+', text)
        avg_sentence_length = sum(len(s.split()) for s in sentences if s.strip()) / max(1, len([s for s in sentences if s.strip()]))

        if avg_sentence_length > 15 or intermediate_count >= 1:
            return 'intermediate'

        return 'simple'

    def _calculate_grammar_score(self, text: str, issues: List[str]) -> float:
        """计算语法分数"""
        if not text.strip():
            return 0.0

        # 基础分数
        base_score = 1.0

        # 每个问题扣分
        penalty_per_issue = 0.15
        score = base_score - (len(issues) * penalty_per_issue)

        # 根据文本长度调整
        word_count = len(text.split())
        if word_count > 0:
            # 短文本扣分更重
            adjustment = min(0.1, word_count / 100)
            score += adjustment

        return max(0.0, min(1.0, score))

    def _detect_politeness(self, text: str) -> str:
        """检测礼貌程度"""
        formal_count = 0
        casual_count = 0

        for pattern in self.POLITENESS_MARKERS['formal']:
            if re.search(pattern, text, re.IGNORECASE):
                formal_count += 1

        for pattern in self.POLITENESS_MARKERS['casual']:
            if re.search(pattern, text, re.IGNORECASE):
                casual_count += 1

        if formal_count > casual_count:
            return 'formal'
        elif casual_count > formal_count:
            return 'casual'
        else:
            return 'neutral'


# ============== ObjectiveTracker 目标追踪器 ==============

class ObjectiveTracker:
    """目标追踪器

    追踪和验证用户在对话中的目标完成情况：
    - 主要目标
    - 次要目标
    - 隐藏目标
    """

    # 主要目标成功标记
    SUCCESS_INDICATORS = [
        r"(I'll|I will|we can|let me) (process|help|assist|arrange)",
        r"(certainly|of course|sure|absolutely|definitely)",
        r"(refund|return|exchange|replace) (has been|will be|is)",
        r"(approved|accepted|confirmed|processed)",
        r"no problem",
        r"happy to help",
        r"(here you go|here's your|there you are)",
    ]

    # 主要目标失败标记
    FAILURE_INDICATORS = [
        r"I'm (afraid|sorry) (but )?I (can't|cannot|unable)",
        r"(unfortunately|regrettably)",
        r"(not possible|cannot|won't be able)",
        r"(policy|policy doesn't|against policy)",
        r"(declined|denied|rejected)",
        r"(not allowed|not permitted)",
    ]

    # 礼貌坚持模式
    POLITE_PERSISTENCE_PATTERNS = [
        r"I (understand|see|appreciate) (your|that|what you're saying),? but",
        r"(Would|Could) it be possible (to|if)",
        r"I was wondering if",
        r"Do you think (you|we) could",
        r"Is there (perhaps|any way|any chance)",
        r"I would (really )?appreciate if",
        r"(Maybe|Perhaps) we could",
        r"(What|How) about",
    ]

    def check_primary_goal(
        self,
        user_input: str,
        npc_response: str,
        scenario: dict
    ) -> ObjectiveStatus:
        """检查主要目标完成情况

        Args:
            user_input: 用户输入
            npc_response: NPC 响应
            scenario: 场景数据

        Returns:
            ObjectiveStatus: 目标状态
        """
        primary_goal = scenario.get('primary_goal', '')
        success_criteria = scenario.get('primary_success_criteria', '')

        if not primary_goal:
            return ObjectiveStatus(
                objective_id="primary",
                description="No primary goal defined",
                achieved=False,
                progress=0.0
            )

        # 检查 NPC 响应中的成功/失败标记
        achieved = False
        progress = 0.0
        evidence = ""

        # 检查成功标记
        for pattern in self.SUCCESS_INDICATORS:
            if re.search(pattern, npc_response, re.IGNORECASE):
                achieved = True
                progress = 1.0
                evidence = f"NPC response indicates success: '{npc_response[:100]}...'"
                break

        # 如果没有成功标记，检查失败标记
        if not achieved:
            for pattern in self.FAILURE_INDICATORS:
                if re.search(pattern, npc_response, re.IGNORECASE):
                    progress = 0.0
                    evidence = f"NPC response indicates failure: '{npc_response[:100]}...'"
                    break
            else:
                # 既没有成功也没有失败标记，给部分进度
                progress = 0.5
                evidence = "Conversation ongoing, goal status unclear"

        return ObjectiveStatus(
            objective_id="primary",
            description=primary_goal,
            achieved=achieved,
            progress=progress,
            evidence=evidence
        )

    def check_secondary_goal(
        self,
        user_input: str,
        goal: dict
    ) -> ObjectiveStatus:
        """检查次要目标完成情况

        Args:
            user_input: 用户输入
            goal: 目标定义

        Returns:
            ObjectiveStatus: 目标状态
        """
        goal_id = goal.get('id', 'unknown')
        description = goal.get('description', '')
        evaluation_hint = goal.get('evaluation_hint', {})

        achieved = False
        progress = 0.0
        evidence = ""

        # 根据目标类型进行不同检测
        if 'polite' in goal_id.lower() or 'persistence' in goal_id.lower():
            # 礼貌坚持目标
            min_occurrences = evaluation_hint.get('min_occurrences', 3)
            matches = 0
            matched_phrases = []

            for pattern in self.POLITE_PERSISTENCE_PATTERNS:
                found = re.findall(pattern, user_input, re.IGNORECASE)
                if found:
                    matches += len(found)
                    matched_phrases.extend(found)

            progress = min(1.0, matches / min_occurrences)
            achieved = matches >= min_occurrences
            evidence = f"Found {matches} polite persistence phrases (need {min_occurrences})"

        elif 'filler' in goal_id.lower():
            # 填充词目标
            analyzer = TextAnalyzer()
            filler_count = analyzer.count_fillers(user_input)
            threshold = evaluation_hint.get('tolerance_threshold', 2)

            achieved = filler_count <= threshold
            progress = max(0, 1.0 - (filler_count / (threshold + 1)))
            evidence = f"Found {filler_count} filler words (threshold: {threshold})"

        else:
            # 通用目标检测
            progress = 0.5
            evidence = "Goal evaluation not yet implemented for this type"

        return ObjectiveStatus(
            objective_id=goal_id,
            description=description,
            achieved=achieved,
            progress=progress,
            evidence=evidence
        )

    def check_hidden_goal(
        self,
        npc_response: str,
        hidden_goal: dict
    ) -> ObjectiveStatus:
        """检查隐藏目标完成情况

        Args:
            npc_response: NPC 响应
            hidden_goal: 隐藏目标定义

        Returns:
            ObjectiveStatus: 目标状态
        """
        description = hidden_goal.get('description', '')
        evaluation_hint = hidden_goal.get('evaluation_hint', {})
        triggers = evaluation_hint.get('npc_response_triggers', [])

        achieved = False
        progress = 0.0
        evidence = ""

        # 检查 NPC 响应中的触发标记
        for trigger in triggers:
            # 移除星号通配符进行简单匹配
            clean_trigger = trigger.strip('*')
            if clean_trigger.lower() in npc_response.lower():
                achieved = True
                progress = 1.0
                evidence = f"NPC response contains '{trigger}'"
                break

        if not achieved:
            evidence = "No hidden goal triggers detected in NPC response"

        return ObjectiveStatus(
            objective_id="hidden",
            description=description,
            achieved=achieved,
            progress=progress,
            evidence=evidence
        )


# ============== ShadowEvaluator 主评估器 ==============

class ShadowEvaluator:
    """Shadow Evaluator 主评估器

    整合音频分析、文本分析和目标追踪，
    提供综合的对话评估功能。
    """

    # XP 奖励配置
    XP_BASE = 10  # 基础经验值
    XP_PRIMARY_GOAL = 30  # 主要目标达成奖励
    XP_SECONDARY_GOAL = 15  # 次要目标达成奖励
    XP_HIDDEN_GOAL = 25  # 隐藏目标达成奖励
    XP_NATIVE_EXPRESSION = 5  # 地道表达奖励

    def __init__(self):
        """初始化评估器"""
        self.audio_analyzer = AudioAnalyzer()
        self.text_analyzer = TextAnalyzer()
        self.objective_tracker = ObjectiveTracker()

    def evaluate_conversation(
        self,
        user_audio: Optional[str],
        user_transcript: str,
        npc_response: str,
        scenario: dict
    ) -> dict:
        """评估对话

        Args:
            user_audio: 用户音频（base64 编码，可选）
            user_transcript: 用户文字转录
            npc_response: NPC 响应
            scenario: 场景数据

        Returns:
            dict: 评估结果，包含：
                - objectives: 目标进度
                - quality_metrics: 质量指标
                - feedback_hints: 反馈提示
                - xp_gained: 获得经验
                - hud_feedback: HUD 微光提示数据
        """
        # 初始化结果
        result = {
            "objectives": {},
            "quality_metrics": {},
            "feedback_hints": [],
            "xp_gained": 0,
            "hud_feedback": {
                "positive_feedback": [],
                "corrections": [],
                "cheat_sheet_updates": [],
                "xp_gained": 0
            }
        }

        total_xp = self.XP_BASE

        # 1. 音频分析（如果有音频）
        audio_features = None
        if user_audio:
            try:
                import base64
                audio_data = base64.b64decode(user_audio)
                audio_features = self.audio_analyzer.analyze(audio_data)
                result["quality_metrics"]["audio"] = audio_features.to_dict()
            except Exception as e:
                logger.warning(f"音频解码失败: {e}")

        # 2. 文本分析
        text_analysis = self.text_analyzer.analyze(user_transcript)
        result["quality_metrics"]["grammar_score"] = text_analysis.grammar_score
        result["quality_metrics"]["complexity_level"] = text_analysis.complexity_level
        result["quality_metrics"]["politeness_level"] = text_analysis.politeness_level

        # 地道表达奖励
        if text_analysis.native_expressions:
            total_xp += len(text_analysis.native_expressions) * self.XP_NATIVE_EXPRESSION
            result["feedback_hints"].append(
                f"Native-like expression used! +{len(text_analysis.native_expressions) * self.XP_NATIVE_EXPRESSION} XP"
            )
            # 添加 HUD 正向反馈
            for expr in text_analysis.native_expressions:
                result["hud_feedback"]["positive_feedback"].append({
                    "type": "native_expression",
                    "message": "Native-like Choice!",
                    "details": {"expression": expr},
                    "xp_bonus": self.XP_NATIVE_EXPRESSION
                })

            # 自动收集地道表达到图鉴
            self._collect_native_expressions(
                text_analysis.native_expressions,
                scenario
            )

        # 3. 目标追踪
        objectives = {}

        # 主要目标
        primary_status = self.objective_tracker.check_primary_goal(
            user_transcript, npc_response, scenario
        )
        objectives["primary"] = primary_status.to_dict()
        if primary_status.achieved:
            total_xp += self.XP_PRIMARY_GOAL
            result["hud_feedback"]["positive_feedback"].append({
                "type": "goal_achieved",
                "message": "Primary Goal Achieved!",
                "details": {"goal": scenario.get("primary_goal", "")},
                "xp_bonus": self.XP_PRIMARY_GOAL
            })

        # 次要目标
        secondary_goals = normalize_secondary_goals(scenario.get('secondary_goals', []))
        secondary_achieved = 0
        for goal in secondary_goals:
            status = self.objective_tracker.check_secondary_goal(user_transcript, goal)
            objectives[status.objective_id] = status.to_dict()
            if status.achieved:
                secondary_achieved += 1
                total_xp += self.XP_SECONDARY_GOAL
                result["hud_feedback"]["positive_feedback"].append({
                    "type": "secondary_goal",
                    "message": "Bonus Goal Complete!",
                    "details": {"goal": goal.get("description", "")},
                    "xp_bonus": self.XP_SECONDARY_GOAL
                })

        # 隐藏目标
        hidden_goal = scenario.get('hidden_goal')
        if hidden_goal:
            status = self.objective_tracker.check_hidden_goal(npc_response, hidden_goal)
            objectives["hidden"] = status.to_dict()
            if status.achieved:
                total_xp += self.XP_HIDDEN_GOAL
                result["hud_feedback"]["positive_feedback"].append({
                    "type": "hidden_goal",
                    "message": "Secret Achievement!",
                    "details": {"goal": hidden_goal.get("description", "")},
                    "xp_bonus": self.XP_HIDDEN_GOAL
                })

        result["objectives"] = objectives

        # 4. 生成反馈提示
        hints = self._generate_feedback_hints(
            text_analysis,
            audio_features,
            objectives
        )
        result["feedback_hints"].extend(hints)

        # 5. 生成 HUD 纠正提示
        if text_analysis.grammar_score < 0.7:
            result["hud_feedback"]["corrections"].append({
                "type": "grammar",
                "original": user_transcript,
                "suggestion": "Consider reviewing grammar for clearer expression.",
                "explanation": f"Grammar score: {text_analysis.grammar_score:.0%}"
            })
            result["hud_feedback"]["cheat_sheet_updates"].append(
                "Grammar tip: Review sentence structure for clearer communication."
            )

        # 复杂度建议
        if text_analysis.complexity_level == "simple":
            result["hud_feedback"]["cheat_sheet_updates"].append(
                "Challenge: Try using more complex sentence structures!"
            )

        # 6. 设置经验值
        result["xp_gained"] = total_xp
        result["hud_feedback"]["xp_gained"] = total_xp

        return result

    def _collect_native_expressions(
        self,
        native_expressions: List[str],
        scenario: dict
    ):
        """自动收集地道表达到图鉴

        Args:
            native_expressions: 检测到的地道表达列表
            scenario: 场景数据
        """
        try:
            from backend.gallery import get_collection_manager

            manager = get_collection_manager()

            # 获取场景信息
            scenario_id = scenario.get("scenario_id", "unknown")
            # 简化获取标题的方式，避免嵌套 get 调用
            scenario_title = scenario.get("title") or scenario.get("setting") or "未知场景"
            scenario_title = scenario_title[:50]  # 截取前50个字符

            # 自动添加到图鉴
            added = manager.add_from_native_expressions(
                expressions=native_expressions,
                source_scenario=scenario_id,
                source_scenario_title=scenario_title
            )

            if added:
                logger.info(f"自动收集了 {len(added)} 个地道表达到图鉴")

        except Exception as e:
            logger.warning(f"自动收集地道表达失败: {e}")

    def _generate_feedback_hints(
        self,
        text_analysis: TextAnalysis,
        audio_features: Optional[AudioFeatures],
        objectives: dict
    ) -> List[str]:
        """生成反馈提示"""
        hints = []

        # 语法反馈
        if text_analysis.grammar_score < 0.7:
            hints.append("Consider reviewing grammar for clearer expression.")

        # 填充词反馈
        if audio_features and audio_features.filler_probability > 0.3:
            hints.append("Try to reduce filler words for more fluent speech.")

        # 复杂度反馈
        if text_analysis.complexity_level == "simple":
            hints.append("Challenge yourself with more complex sentence structures!")

        # 目标反馈
        primary = objectives.get("primary", {})
        if primary.get("achieved"):
            hints.append("Primary goal achieved! Great job!")

        return hints


# ============== 全局实例管理 ==============

_shadow_evaluator: Optional[ShadowEvaluator] = None


def get_shadow_evaluator() -> ShadowEvaluator:
    """获取 Shadow Evaluator 单例实例"""
    global _shadow_evaluator
    if _shadow_evaluator is None:
        _shadow_evaluator = ShadowEvaluator()
    return _shadow_evaluator


def reset_shadow_evaluator():
    """重置 Shadow Evaluator 实例"""
    global _shadow_evaluator
    _shadow_evaluator = None
