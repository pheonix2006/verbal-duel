/**
 * Voice Chat 前端逻辑
 * 处理录音、API 调用和 UI 更新
 */

// ============== 场景模式检测 ==============
const urlParams = new URLSearchParams(window.location.search);
const isPracticeMode = urlParams.get('mode') === 'practice';
let currentScenario = null;

// ============== 应用状态 ==============
const state = {
    isRecording: false,
    isProcessing: false,
    hasPermission: false,
    mediaRecorder: null,
    audioChunks: [],
    currentAudio: null,
    // 侧边栏状态
    sidebarOpen: window.innerWidth > 1024, // 大屏默认展开
    // 音频配置：后端是否转换音频格式
    audioConfig: {
        convertAudioBackend: true,
        audioFormat: 'wav'  // 'wav' 或 'pcm16'
    },
    // 系统提示词组件状态
    systemPromptState: {
        isExpanded: true,  // 默认展开
        currentPrompt: '',
        storageKey: 'voicechat_system_prompt'
    },
    // 会话状态
    conversationState: {
        conversations: [],
        currentConversationId: null,
        isLoadingConversations: false
    },
    // 音频波形可视化
    audioContext: null,
    analyser: null,
    dataArray: null,
    animationId: null,
    // 用户偏好设置
    userPreferences: {
        theme: 'light',          // 'light' 或 'dark'
        soundEnabled: true,      // 音效开关
        shortcutsHintShown: false // 是否已显示快捷键提示
    }
};

// ============== 音效系统（Web Audio API） ==============
const soundSystem = {
    audioContext: null,

    /**
     * 初始化音频上下文（需要用户交互后调用）
     */
    init() {
        if (!this.audioContext) {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        }
        // 确保音频上下文处于运行状态
        if (this.audioContext.state === 'suspended') {
            this.audioContext.resume();
        }
    },

    /**
     * 播放按钮点击音效（清脆的"咔嗒"声）
     */
    playClick() {
        if (!state.userPreferences.soundEnabled) return;
        this.init();

        const osc = this.audioContext.createOscillator();
        const gain = this.audioContext.createGain();

        osc.connect(gain);
        gain.connect(this.audioContext.destination);

        osc.frequency.setValueAtTime(800, this.audioContext.currentTime);
        osc.frequency.exponentialRampToValueAtTime(400, this.audioContext.currentTime + 0.05);

        gain.gain.setValueAtTime(0.15, this.audioContext.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.05);

        osc.start(this.audioContext.currentTime);
        osc.stop(this.audioContext.currentTime + 0.05);
    },

    /**
     * 播放目标达成音效（上升的和弦）
     */
    playSuccess() {
        if (!state.userPreferences.soundEnabled) return;
        this.init();

        const notes = [523.25, 659.25, 783.99, 1046.50]; // C5, E5, G5, C6

        notes.forEach((freq, i) => {
            const osc = this.audioContext.createOscillator();
            const gain = this.audioContext.createGain();

            osc.connect(gain);
            gain.connect(this.audioContext.destination);

            osc.type = 'sine';
            osc.frequency.setValueAtTime(freq, this.audioContext.currentTime + i * 0.08);

            gain.gain.setValueAtTime(0, this.audioContext.currentTime + i * 0.08);
            gain.gain.linearRampToValueAtTime(0.12, this.audioContext.currentTime + i * 0.08 + 0.02);
            gain.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + i * 0.08 + 0.3);

            osc.start(this.audioContext.currentTime + i * 0.08);
            osc.stop(this.audioContext.currentTime + i * 0.08 + 0.3);
        });
    },

    /**
     * 播放录音开始音效（低沉的"嘟"）
     */
    playRecordStart() {
        if (!state.userPreferences.soundEnabled) return;
        this.init();

        const osc = this.audioContext.createOscillator();
        const gain = this.audioContext.createGain();

        osc.connect(gain);
        gain.connect(this.audioContext.destination);

        osc.type = 'sine';
        osc.frequency.setValueAtTime(440, this.audioContext.currentTime);

        gain.gain.setValueAtTime(0.2, this.audioContext.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.15);

        osc.start(this.audioContext.currentTime);
        osc.stop(this.audioContext.currentTime + 0.15);
    },

    /**
     * 播放录音结束音效（双音"嘟嘟"）
     */
    playRecordEnd() {
        if (!state.userPreferences.soundEnabled) return;
        this.init();

        [440, 550].forEach((freq, i) => {
            const osc = this.audioContext.createOscillator();
            const gain = this.audioContext.createGain();

            osc.connect(gain);
            gain.connect(this.audioContext.destination);

            osc.type = 'sine';
            osc.frequency.setValueAtTime(freq, this.audioContext.currentTime + i * 0.1);

            gain.gain.setValueAtTime(0.15, this.audioContext.currentTime + i * 0.1);
            gain.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + i * 0.1 + 0.1);

            osc.start(this.audioContext.currentTime + i * 0.1);
            osc.stop(this.audioContext.currentTime + i * 0.1 + 0.1);
        });
    },

    /**
     * 播放错误音效（下降的音调）
     */
    playError() {
        if (!state.userPreferences.soundEnabled) return;
        this.init();

        const osc = this.audioContext.createOscillator();
        const gain = this.audioContext.createGain();

        osc.connect(gain);
        gain.connect(this.audioContext.destination);

        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(300, this.audioContext.currentTime);
        osc.frequency.exponentialRampToValueAtTime(150, this.audioContext.currentTime + 0.2);

        gain.gain.setValueAtTime(0.1, this.audioContext.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.2);

        osc.start(this.audioContext.currentTime);
        osc.stop(this.audioContext.currentTime + 0.2);
    }
};

// ============== 快捷键系统 ==============
const shortcutsConfig = {
    ' ': { action: 'toggleRecording', desc: '开始/停止录音' },
    'm': { action: 'toggleMute', desc: '静音/取消静音' },
    'Escape': { action: 'closePanel', desc: '关闭设置面板' },
    '?': { action: 'showShortcuts', desc: '显示快捷键帮助' },
    'n': { action: 'newChat', desc: '新建对话' },
    't': { action: 'toggleTheme', desc: '切换主题' },
    's': { action: 'openSettings', desc: '打开设置' }
};

/**
 * 处理键盘快捷键
 */
function handleKeyboardShortcut(e) {
    // 忽略在输入框中的按键
    if (e.target.tagName === 'TEXTAREA' || e.target.tagName === 'INPUT') {
        // 但 Escape 键仍然可以关闭面板
        if (e.key !== 'Escape') return;
    }

    const key = e.key;
    const config = shortcutsConfig[key];

    if (!config) return;

    e.preventDefault();
    soundSystem.playClick();

    switch (config.action) {
        case 'toggleRecording':
            handleRecordingToggle();
            break;
        case 'toggleMute':
            toggleMute();
            break;
        case 'closePanel':
            closeAllPanels();
            break;
        case 'showShortcuts':
            toggleShortcutsPanel();
            break;
        case 'newChat':
            createNewConversation();
            break;
        case 'toggleTheme':
            toggleTheme();
            break;
        case 'openSettings':
            openSettings();
            break;
    }
}

/**
 * 处理录音切换（空格键）
 */
function handleRecordingToggle() {
    if (state.isRecording) {
        stopRecording();
    } else {
        // 模拟按住录音
        startRecording();
        // 空格键录音模式：按下开始，再次按下停止
        // 不需要自动停止
    }
}

/**
 * 切换静音状态
 */
function toggleMute() {
    state.userPreferences.soundEnabled = !state.userPreferences.soundEnabled;
    saveUserPreferences();

    // 显示状态提示
    const message = state.userPreferences.soundEnabled ? '音效已开启' : '音效已关闭';
    showError(message);

    // 如果开启，播放确认音
    if (state.userPreferences.soundEnabled) {
        soundSystem.playClick();
    }
}

/**
 * 关闭所有面板
 */
function closeAllPanels() {
    closeSettings();
    closeSidebar();
    closeShortcutsPanel();
}

/**
 * 显示/隐藏快捷键面板
 */
function toggleShortcutsPanel() {
    let panel = document.getElementById('shortcutsPanel');

    if (panel && panel.classList.contains('show')) {
        closeShortcutsPanel();
    } else {
        showShortcutsPanel();
    }
}

/**
 * 显示快捷键面板
 */
function showShortcutsPanel() {
    let panel = document.getElementById('shortcutsPanel');

    if (!panel) {
        panel = createShortcutsPanel();
        document.body.appendChild(panel);
    }

    panel.classList.add('show');

    // 标记已显示
    if (!state.userPreferences.shortcutsHintShown) {
        state.userPreferences.shortcutsHintShown = true;
        saveUserPreferences();
    }
}

/**
 * 关闭快捷键面板
 */
function closeShortcutsPanel() {
    const panel = document.getElementById('shortcutsPanel');
    if (panel) {
        panel.classList.remove('show');
    }
}

/**
 * 创建快捷键面板 DOM
 */
function createShortcutsPanel() {
    const panel = document.createElement('div');
    panel.id = 'shortcutsPanel';
    panel.className = 'shortcuts-panel';

    let shortcutsHTML = '<h3>快捷键</h3><div class="shortcuts-list">';

    Object.entries(shortcutsConfig).forEach(([key, config]) => {
        const displayKey = key === ' ' ? 'Space' : key;
        shortcutsHTML += `
            <div class="shortcut-item">
                <span class="shortcut-desc">${config.desc}</span>
                <span class="shortcut-key">${displayKey}</span>
            </div>
        `;
    });

    shortcutsHTML += '</div><button class="shortcuts-close" onclick="closeShortcutsPanel()">关闭 (Esc)</button>';
    panel.innerHTML = shortcutsHTML;

    // 点击背景关闭
    panel.addEventListener('click', (e) => {
        if (e.target === panel) {
            closeShortcutsPanel();
        }
    });

    return panel;
}

// ============== 主题切换系统 ==============
/**
 * 切换主题
 */
function toggleTheme() {
    const currentTheme = state.userPreferences.theme;
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';

    applyTheme(newTheme);
    state.userPreferences.theme = newTheme;
    saveUserPreferences();
}

/**
 * 应用主题
 */
function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);

    // 更新主题切换按钮图标
    const themeButton = document.getElementById('themeToggle');
    if (themeButton) {
        // 太阳图标（暗色模式下显示，表示切换到亮色）
        const sunIcon = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="12" cy="12" r="5" stroke="currentColor" stroke-width="2"/>
            <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>`;
        // 月亮图标（亮色模式下显示，表示切换到暗色）
        const moonIcon = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>`;

        themeButton.innerHTML = theme === 'dark' ? sunIcon : moonIcon;
        themeButton.title = theme === 'dark' ? '切换到亮色模式' : '切换到暗色模式';
    }
}

/**
 * 初始化主题
 */
function initTheme() {
    // 加载保存的主题
    loadUserPreferences();

    // 检查系统偏好（如果没有手动设置）
    if (!state.userPreferences.theme || state.userPreferences.theme === 'auto') {
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        applyTheme(prefersDark ? 'dark' : 'light');
    } else {
        applyTheme(state.userPreferences.theme);
    }

    // 监听系统主题变化
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
        if (!state.userPreferences.theme || state.userPreferences.theme === 'auto') {
            applyTheme(e.matches ? 'dark' : 'light');
        }
    });
}

// ============== 用户偏好持久化 ==============
const PREFERENCES_STORAGE_KEY = 'voicechat_preferences';

/**
 * 保存用户偏好到 localStorage
 * 注意：JSON.stringify 也可能抛出异常（如循环引用），需一起放入 try-catch
 */
function saveUserPreferences() {
    try {
        const serialized = JSON.stringify(state.userPreferences);
        localStorage.setItem(PREFERENCES_STORAGE_KEY, serialized);
    } catch (e) {
        console.warn('保存用户偏好失败:', e);
    }
}

/**
 * 从 localStorage 加载用户偏好
 */
function loadUserPreferences() {
    try {
        const saved = localStorage.getItem(PREFERENCES_STORAGE_KEY);
        if (saved) {
            const prefs = JSON.parse(saved);
            state.userPreferences = { ...state.userPreferences, ...prefs };
        }
    } catch (e) {
        console.warn('加载用户偏好失败:', e);
    }
}

/**
 * 创建主题切换按钮
 */
function createThemeToggleButton() {
    const themeButton = document.createElement('button');
    themeButton.id = 'themeToggle';
    themeButton.className = 'theme-toggle';
    themeButton.title = '切换主题';
    themeButton.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="12" cy="12" r="5" stroke="currentColor" stroke-width="2"/>
        <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
    </svg>`;

    themeButton.addEventListener('click', () => {
        soundSystem.playClick();
        toggleTheme();
    });

    // 插入到顶部栏（在状态指示器之前）
    const topBarActions = document.querySelector('.top-bar-actions');
    if (topBarActions) {
        topBarActions.insertBefore(themeButton, topBarActions.firstChild);
    }

    // 绑定音效开关
    bindSoundEnabledToggle();

    return themeButton;
}

/**
 * 绑定音效开关
 */
function bindSoundEnabledToggle() {
    const soundToggle = document.getElementById('soundEnabledToggle');
    if (soundToggle) {
        // 初始化状态
        soundToggle.checked = state.userPreferences.soundEnabled;

        // 绑定变化事件
        soundToggle.addEventListener('change', (e) => {
            state.userPreferences.soundEnabled = e.target.checked;
            saveUserPreferences();

            // 如果开启，播放确认音
            if (state.userPreferences.soundEnabled) {
                soundSystem.playClick();
            }

            const message = e.target.checked ? '音效已开启' : '音效已关闭';
            showError(message);
        });
    }
}

// ============== DOM 元素 ==============
const elements = {
    recordButton: document.getElementById('recordButton'),
    recordStatus: document.getElementById('recordStatus'),
    historyContainer: document.getElementById('historyContainer'),
    statusIndicator: document.getElementById('statusIndicator'),
    statusText: document.querySelector('.status-text'),
    systemPrompt: document.getElementById('systemPrompt'),
    exportButton: document.getElementById('exportButton'),
    clearButton: document.getElementById('clearButton'),
    errorToast: document.getElementById('errorToast'),
    // 新增元素
    sidebar: document.getElementById('sidebar'),
    sidebarOverlay: document.getElementById('sidebarOverlay'),
    menuButton: document.getElementById('menuButton'),
    hamburgerButton: document.getElementById('hamburgerButton'),
    settingsPanel: document.getElementById('settingsPanel'),
    settingsButton: document.getElementById('settingsButton'),
    closeSettings: document.getElementById('closeSettings'),
    newChatButton: document.getElementById('newChatButton'),
    // 系统提示词组件元素
    systemPromptWrapper: document.getElementById('systemPromptWrapper'),
    systemPromptCollapsed: document.getElementById('systemPromptCollapsed'),
    systemPromptExpanded: document.getElementById('systemPromptExpanded'),
    systemPromptPreview: document.getElementById('systemPromptPreview'),
    mainSystemPrompt: document.getElementById('mainSystemPrompt'),
    expandPromptBtn: document.getElementById('expandPromptBtn'),
    collapsePromptBtn: document.getElementById('collapsePromptBtn'),
    applyPromptBtn: document.getElementById('applyPromptBtn'),
    // 音频波形可视化元素
    audioWaveform: document.getElementById('audioWaveform')
};

// ============== 初始化 ==============
async function init() {
    try {
        // 初始化主题系统
        initTheme();

        // 创建主题切换按钮
        createThemeToggleButton();

        // 检查服务状态
        await checkServiceHealth();

        // 请求麦克风权限
        await requestMicrophonePermission();

        // 初始化系统提示词组件
        initSystemPromptComponent();

        // 检查场景模式
        if (isPracticeMode) {
            await loadScenario();
        }

        // 加载会话列表
        await loadConversations();

        // 加载当前会话的消息
        if (state.conversationState.currentConversationId) {
            await loadConversationDetail(state.conversationState.currentConversationId);
        }

        // 设置默认提示词
        const config = await fetchConfig();
        if (config.default_system_prompt) {
            elements.systemPrompt.value = config.default_system_prompt;
            // 如果 localStorage 没有保存的提示词，使用默认值
            if (!state.systemPromptState.currentPrompt) {
                state.systemPromptState.currentPrompt = config.default_system_prompt;
                updatePromptDisplay();
                savePromptToStorage();
            }
        }

        // 绑定事件
        bindEvents();

        // 绑定键盘快捷键
        document.addEventListener('keydown', handleKeyboardShortcut);

        // 更新状态为在线
        updateStatus('online');

        // 首次访问时显示快捷键提示（延迟显示）
        if (!state.userPreferences.shortcutsHintShown) {
            setTimeout(() => {
                // 仅显示一次提示
                showError('按 ? 查看快捷键');
            }, 2000);
        }
    } catch (error) {
        console.error('初始化失败:', error);
        showError('初始化失败: ' + error.message);
        updateStatus('offline');
    } finally {
        // 无论初始化成功与否，都初始化浮动导航
        initFloatingNav();
    }
}

// ============== 服务健康检查 ==============
async function checkServiceHealth() {
    try {
        const response = await fetch('/health');
        if (!response.ok) {
            throw new Error('服务不可用');
        }
        const data = await response.json();
        return data;
    } catch (error) {
        throw new Error('无法连接到服务器');
    }
}

// ============== 麦克风权限 ==============
async function requestMicrophonePermission() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        state.hasPermission = true;
        elements.recordButton.disabled = false;

        // 停止测试流
        stream.getTracks().forEach(track => track.stop());
    } catch (error) {
        state.hasPermission = false;
        elements.recordButton.disabled = true;
        showError('无法访问麦克风，请允许麦克风权限后刷新页面');
        throw error;
    }
}

// ============== 获取配置 ==============
async function fetchConfig() {
    try {
        const response = await fetch('/config');
        if (!response.ok) return {};
        const config = await response.json();
        // 保存音频配置到状态
        if (config.convert_audio_backend !== undefined) {
            state.audioConfig.convertAudioBackend = config.convert_audio_backend;
        }
        if (config.audio_format) {
            state.audioConfig.audioFormat = config.audio_format;
        }
        return config;
    } catch (error) {
        console.error('获取配置失败:', error);
        return {};
    }
}

// ============== 事件绑定 ==============
function bindEvents() {
    // 录音按钮 - 鼠标事件
    elements.recordButton.addEventListener('mousedown', startRecording);
    elements.recordButton.addEventListener('mouseup', stopRecording);
    elements.recordButton.addEventListener('mouseleave', cancelRecording);

    // 录音按钮 - 触摸事件
    elements.recordButton.addEventListener('touchstart', (e) => {
        e.preventDefault();
        startRecording();
    });
    elements.recordButton.addEventListener('touchend', (e) => {
        e.preventDefault();
        stopRecording();
    });

    // 导出按钮（添加音效）
    elements.exportButton.addEventListener('click', () => {
        soundSystem.playClick();
        exportHistory();
    });

    // 清空按钮（添加音效）
    elements.clearButton.addEventListener('click', () => {
        soundSystem.playClick();
        clearHistory();
    });

    // 侧边栏切换（添加音效）
    elements.menuButton.addEventListener('click', () => {
        soundSystem.playClick();
        toggleSidebar();
    });

    // 汉堡菜单按钮（移动端）
    if (elements.hamburgerButton) {
        elements.hamburgerButton.addEventListener('click', () => {
            soundSystem.playClick();
            toggleSidebar();
            // 切换汉堡菜单图标状态
            elements.hamburgerButton.classList.toggle('active');
        });
    }

    elements.sidebarOverlay.addEventListener('click', () => {
        closeSidebar();
        if (elements.hamburgerButton) {
            elements.hamburgerButton.classList.remove('active');
        }
    });

    // 设置面板（添加音效）
    elements.settingsButton.addEventListener('click', () => {
        soundSystem.playClick();
        openSettings();
    });
    elements.closeSettings.addEventListener('click', () => {
        soundSystem.playClick();
        closeSettings();
    });

    // 新建对话按钮（添加音效）
    elements.newChatButton.addEventListener('click', () => {
        soundSystem.playClick();
        createNewConversation();
    });

    // 窗口大小变化处理（使用防抖）
    window.addEventListener('resize', debouncedHandleResize);

    // 系统提示词组件事件（添加音效）
    elements.expandPromptBtn.addEventListener('click', () => {
        soundSystem.playClick();
        expandPrompt();
    });
    elements.collapsePromptBtn.addEventListener('click', () => {
        soundSystem.playClick();
        collapsePrompt();
    });
    elements.applyPromptBtn.addEventListener('click', () => {
        soundSystem.playClick();
        applyPrompt();
    });
    elements.mainSystemPrompt.addEventListener('input', onPromptInputChange);

    // 为所有通用按钮添加点击音效
    document.querySelectorAll('.icon-button, .action-button, .nav-btn, .primary-btn, .secondary-btn').forEach(btn => {
        btn.addEventListener('click', () => soundSystem.playClick());
    });
}

// ============== 音频波形可视化 ==============
/**
 * 启动波形动画循环
 */
function startWaveformAnimation() {
    if (!state.analyser || !elements.audioWaveform) return;

    const canvas = elements.audioWaveform;
    const ctx = canvas.getContext('2d');

    // 设置 Canvas 实际尺寸（考虑设备像素比）
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);

    const bufferLength = state.analyser.frequencyBinCount;
    const barCount = 32; // 显示的柱子数量
    const barWidth = (rect.width / barCount) - 2;

    function draw() {
        if (!state.isRecording) return;

        state.animationId = requestAnimationFrame(draw);

        // 获取频域数据
        state.analyser.getByteFrequencyData(state.dataArray);

        // 清空画布
        ctx.clearRect(0, 0, rect.width, rect.height);

        // 绘制波形
        for (let i = 0; i < barCount; i++) {
            // 将数据映射到柱子
            const dataIndex = Math.floor(i * bufferLength / barCount);
            const value = state.dataArray[dataIndex];

            // 计算柱子高度（最小 4px，最大 canvas 高度）
            const barHeight = Math.max(4, (value / 255) * rect.height * 0.9);

            // 计算位置（居中对齐）
            const x = i * (barWidth + 2);
            const y = (rect.height - barHeight) / 2;

            // 创建渐变
            const gradient = ctx.createLinearGradient(x, y, x, y + barHeight);
            gradient.addColorStop(0, '#818cf8');
            gradient.addColorStop(0.5, '#6366f1');
            gradient.addColorStop(1, '#4f46e5');

            // 绘制圆角矩形
            ctx.fillStyle = gradient;
            roundRect(ctx, x, y, barWidth, barHeight, barWidth / 2);
        }
    }

    draw();
}

/**
 * 停止波形动画
 */
function stopWaveformAnimation() {
    if (state.animationId) {
        cancelAnimationFrame(state.animationId);
        state.animationId = null;
    }

    // 清空画布
    if (elements.audioWaveform) {
        const canvas = elements.audioWaveform;
        const ctx = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
    }
}

/**
 * 绘制圆角矩形辅助函数
 */
function roundRect(ctx, x, y, width, height, radius) {
    if (width < 2 * radius) radius = width / 2;
    if (height < 2 * radius) radius = height / 2;
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.arcTo(x + width, y, x + width, y + height, radius);
    ctx.arcTo(x + width, y + height, x, y + height, radius);
    ctx.arcTo(x, y + height, x, y, radius);
    ctx.arcTo(x, y, x + width, y, radius);
    ctx.closePath();
    ctx.fill();
}

// ============== 录音功能 ==============
async function startRecording() {
    if (!state.hasPermission || state.isProcessing) return;

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

        // 创建 AudioContext 和 AnalyserNode 用于波形可视化
        if (!state.audioContext) {
            state.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        }
        state.analyser = state.audioContext.createAnalyser();
        state.analyser.fftSize = 256; // 决定波形的精细程度
        const bufferLength = state.analyser.frequencyBinCount;
        state.dataArray = new Uint8Array(bufferLength);

        // 连接音频源到分析器
        const source = state.audioContext.createMediaStreamSource(stream);
        source.connect(state.analyser);

        // 启动波形绘制动画
        startWaveformAnimation();

        // 创建 MediaRecorder
        const options = { mimeType: 'audio/webm' };
        if (!MediaRecorder.isTypeSupported(options.mimeType)) {
            options.mimeType = ''; // 使用默认格式
        }

        state.mediaRecorder = new MediaRecorder(stream, options);
        state.audioChunks = [];

        // 收集音频数据
        state.mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                state.audioChunks.push(event.data);
            }
        };

        // 开始录音
        state.mediaRecorder.start();
        state.isRecording = true;

        // 播放录音开始音效
        soundSystem.playRecordStart();

        // 更新 UI
        elements.recordButton.classList.add('recording');
        elements.recordButton.querySelector('.record-text').textContent = '松开发送';
        elements.recordStatus.textContent = '正在录音...';
        elements.audioWaveform.classList.add('active');
    } catch (error) {
        console.error('开始录音失败:', error);
        soundSystem.playError();
        showError('开始录音失败: ' + error.message);
    }
}

function stopRecording() {
    if (!state.isRecording) return;

    state.isRecording = false;

    // 播放录音结束音效
    soundSystem.playRecordEnd();

    // 停止录音
    if (state.mediaRecorder && state.mediaRecorder.state !== 'inactive') {
        state.mediaRecorder.stop();

        state.mediaRecorder.onstop = async () => {
            // 停止所有轨道
            state.mediaRecorder.stream.getTracks().forEach(track => track.stop());

            // 停止波形动画
            stopWaveformAnimation();

            // 处理录音
            await processRecording();
        };
    }

    // 更新 UI
    elements.recordButton.classList.remove('recording');
    elements.recordButton.querySelector('.record-text').textContent = '按住说话';
    elements.audioWaveform.classList.remove('active');
}

function cancelRecording() {
    if (state.isRecording) {
        state.isRecording = false;

        // 播放音效（取消时用较低音量）
        soundSystem.playClick();

        if (state.mediaRecorder) {
            state.mediaRecorder.stream.getTracks().forEach(track => track.stop());
        }

        // 停止波形动画
        stopWaveformAnimation();

        elements.recordButton.classList.remove('recording');
        elements.recordButton.querySelector('.record-text').textContent = '按住说话';
        elements.recordStatus.textContent = '录音已取消';
        elements.audioWaveform.classList.remove('active');
    }
}

// ============== 处理录音 ==============
async function processRecording() {
    if (state.audioChunks.length === 0) {
        elements.recordStatus.textContent = '';
        return;
    }

    state.isProcessing = true;
    elements.recordStatus.textContent = '正在处理...';

    try {
        // 创建音频 Blob
        const audioBlob = new Blob(state.audioChunks, { type: 'audio/webm' });

        // 转换为 base64
        const base64Audio = await blobToBase64(audioBlob);

        // 根据模式选择发送方式
        if (isPracticeMode && currentScenario) {
            await sendAudioForScenario(base64Audio);
        } else {
            await sendChatRequest(base64Audio);
        }
    } catch (error) {
        console.error('处理录音失败:', error);
        showError('处理录音失败: ' + error.message);
    } finally {
        state.isProcessing = false;
        elements.recordStatus.textContent = '';
    }
}

// ============== 发送聊天请求 ==============
async function sendChatRequest(base64Audio) {
    try {
        const requestBody = {
            audio: base64Audio,
            format: 'webm'
        };

        // 添加自定义系统提示词（优先使用主组件的值）
        const customPrompt = state.systemPromptState.currentPrompt || elements.systemPrompt.value.trim();
        if (customPrompt) {
            requestBody.system_prompt = customPrompt;
        }

        const response = await fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });

        if (!response.ok) {
            throw new Error(`请求失败: ${response.status}`);
        }

        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        // 使用 user_transcript 显示用户消息，fallback 到 "（语音消息）"
        const userMessage = data.user_transcript || '（语音消息）';
        addMessageToHistory('user', userMessage, null);
        scrollToBottom();

        // 检查是否有有效的音频数据
        // 注意: 空字符串、null、undefined 都被视为无效
        const hasValidAudio = data.audio && typeof data.audio === 'string' && data.audio.length > 0;

        // 添加 AI 回复到历史
        addMessageToHistory('assistant', data.text || '（语音回复）', hasValidAudio ? data.audio : null);
        scrollToBottom();

    } catch (error) {
        console.error('聊天请求失败:', error);
        showError('请求失败: ' + error.message);
    }
}

// ============== 加载对话历史 ==============
async function loadHistory() {
    try {
        const response = await fetch('/history');
        if (!response.ok) return;

        const history = await response.json();

        if (history && history.length > 0) {
            elements.historyContainer.innerHTML = '';

            history.forEach(item => {
                addMessageToHistory(item.role, item.content, null);
            });

            scrollToBottom();
        }
    } catch (error) {
        console.error('加载历史失败:', error);
    }
}

// ============== 添加消息到历史 ==============
function addMessageToHistory(role, content, audioData) {
    // 移除空状态
    const emptyState = elements.historyContainer.querySelector('.empty-state');
    if (emptyState) {
        emptyState.remove();
    }

    // 创建消息元素
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = role === 'assistant' ? 'AI' : '我';

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = content;

    const meta = document.createElement('div');
    meta.className = 'message-meta';

    // 添加时间
    const time = document.createElement('span');
    time.textContent = new Date().toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit'
    });
    meta.appendChild(time);

    // 添加音频播放器（如果有音频）
    if (audioData) {
        const audioPlayer = createAudioPlayer(audioData);
        meta.appendChild(audioPlayer);
    }

    contentDiv.appendChild(bubble);
    contentDiv.appendChild(meta);
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);

    elements.historyContainer.appendChild(messageDiv);
}

// ============== WAV 格式验证 ==============
/**
 * 检查 base64 编码的音频数据是否为有效的 WAV 格式
 *
 * WAV 文件头格式（前 12 字节）:
 * - 0-3:  "RIFF" (base64: "UklGRg==")
 * - 4-7:  文件大小
 * - 8-11: "WAVE" (base64: "V0FWRQ==")
 *
 * @param {string} base64Audio - base64 编码的音频数据
 * @returns {boolean} 是否为有效的 WAV 格式
 */
function isValidWavBase64(base64Audio) {
    if (!base64Audio || typeof base64Audio !== 'string' || base64Audio.length < 12) {
        return false;
    }

    // WAV 文件头 "RIFF" 的 base64 编码前缀是 "UklGR"
    const riffPrefix = base64Audio.substring(0, 5);
    if (riffPrefix !== 'UklGR') {
        return false;
    }

    // 进一步验证：解码后检查 "RIFF" 和 "WAVE" 标识
    try {
        const decoded = atob(base64Audio);

        // 检查 RIFF 标识 (字节 0-3)
        if (decoded.substring(0, 4) !== 'RIFF') {
            return false;
        }

        // 检查 WAVE 标识 (字节 8-11)
        if (decoded.substring(8, 12) !== 'WAVE') {
            return false;
        }

        return true;
    } catch (e) {
        console.error('[WAV 验证] base64 解码失败:', e);
        return false;
    }
}

// ============== PCM16 转 WAV Base64 ==============
/**
 * 将 base64 编码的 PCM16 音频数据转换为 base64 编码的 WAV 格式
 *
 * @param {string} pcm16Base64 - base64 编码的 PCM16 音频数据
 * @returns {string} base64 编码的 WAV 音频数据
 *
 * WAV 格式说明：
 * - 采样率: 24000 Hz (OpenAI gpt-audio-mini 音频输出标准采样率)
 * - 声道: 单声道 (1 channel)
 * - 位深: 16bit PCM
 * - 字节序: Little-endian
 */
function pcm16ToWavBase64(pcm16Base64) {
    if (!pcm16Base64 || pcm16Base64.length === 0) {
        throw new Error('PCM16 数据为空');
    }

    // 解码 base64 PCM16 数据
    let pcmData;
    try {
        pcmData = atob(pcm16Base64);
    } catch (e) {
        throw new Error('PCM16 base64 解码失败: ' + e.message);
    }

    const pcmLength = pcmData.length;

    // PCM16 数据必须是偶数长度（每个采样 2 字节）
    if (pcmLength % 2 !== 0) {
        console.warn('[WAV 转换] PCM16 数据长度不是偶数，可能有问题');
    }

    const wavLength = 44 + pcmLength; // WAV 头 44 字节 + PCM 数据

    // 创建 WAV 文件缓冲区
    const wavBuffer = new ArrayBuffer(wavLength);
    const view = new DataView(wavBuffer);

    // ============== WAV 文件头结构 (44 字节) ==============
    // 注: 16bit = 2 字节, 单声道 = 1 channel

    // RIFF 块 (0-11)
    writeString(view, 0, 'RIFF');              // 0-3: ChunkID "RIFF"
    view.setUint32(4, wavLength - 8, true);    // 4-7: ChunkSize (文件大小 - 8)
    writeString(view, 8, 'WAVE');              // 8-11: Format "WAVE"

    // fmt 子块 (12-35)
    writeString(view, 12, 'fmt ');             // 12-15: Subchunk1ID "fmt "
    view.setUint32(16, 16, true);              // 16-19: Subchunk1Size (16 for PCM)
    view.setUint16(20, 1, true);               // 20-21: AudioFormat (1 = PCM)
    view.setUint16(22, 1, true);               // 22-23: NumChannels (1 = mono)
    view.setUint32(24, 24000, true);           // 24-27: SampleRate (24000 Hz - OpenAI gpt-audio-mini 标准)
    view.setUint32(28, 48000, true);           // 28-31: ByteRate (24000 * 1 * 2 = 48000)
    view.setUint16(32, 2, true);               // 32-33: BlockAlign (1 * 2 = 2)
    view.setUint16(34, 16, true);              // 34-35: BitsPerSample (16)

    // data 子块 (36-43)
    writeString(view, 36, 'data');             // 36-39: Subchunk2ID "data"
    view.setUint32(40, pcmLength, true);       // 40-43: Subchunk2Size (PCM 数据长度)

    // 写入 PCM 数据 (44 开始)
    for (let i = 0; i < pcmLength; i++) {
        view.setUint8(44 + i, pcmData.charCodeAt(i));
    }

    // 转换回 base64
    const wavBytes = new Uint8Array(wavBuffer);
    let binary = '';
    for (let i = 0; i < wavBytes.byteLength; i++) {
        binary += String.fromCharCode(wavBytes[i]);
    }
    return btoa(binary);
}

/**
 * 辅助函数: 向 DataView 中写入字符串
 */
function writeString(view, offset, string) {
    for (let i = 0; i < string.length; i++) {
        view.setUint8(offset + i, string.charCodeAt(i));
    }
}

// ============== 音频播放器状态管理 ==============
const audioPlayerState = {
    currentPlayer: null,      // 当前播放的 Audio 对象
    currentPlayerElement: null, // 当前播放器的 DOM 元素
    progressUpdateInterval: null,
    isPaused: false
};

// ============== 创建音频播放器 ==============
/**
 * 创建带有进度条和时间显示的音频播放器
 * @param {string} base64Audio - base64 编码的音频数据
 * @returns {HTMLElement} 音频播放器 DOM 元素
 */
function createAudioPlayer(base64Audio) {
    const player = document.createElement('div');
    player.className = 'audio-player';
    player.dataset.audioData = base64Audio;

    player.innerHTML = `
        <button class="audio-play-button" title="播放">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                <path d="M8 5v14l11-7z"/>
            </svg>
        </button>
        <div class="audio-progress-container">
            <div class="audio-progress-bar" title="点击跳转">
                <div class="audio-progress-fill">
                    <div class="audio-progress-handle"></div>
                </div>
            </div>
            <span class="audio-time-display">0:00 / 0:00</span>
        </div>
    `;

    // 绑定事件
    const playButton = player.querySelector('.audio-play-button');
    const progressBar = player.querySelector('.audio-progress-bar');

    playButton.addEventListener('click', () => toggleAudioPlay(player, base64Audio));
    progressBar.addEventListener('click', (e) => seekAudio(player, e));

    return player;
}

// ============== 格式化时间 ==============
/**
 * 将秒数格式化为 MM:SS 格式
 * @param {number} seconds - 秒数
 * @returns {string} 格式化的时间字符串
 */
function formatTime(seconds) {
    if (isNaN(seconds) || !isFinite(seconds)) return '0:00';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

// ============== 播放/暂停切换 ==============
/**
 * 切换音频播放/暂停状态
 * @param {HTMLElement} playerElement - 播放器 DOM 元素
 * @param {string} base64Audio - base64 编码的音频数据
 */
function toggleAudioPlay(playerElement, base64Audio) {
    const isCurrentPlayer = audioPlayerState.currentPlayerElement === playerElement;

    // 如果点击的是当前播放器
    if (isCurrentPlayer && audioPlayerState.currentPlayer) {
        if (audioPlayerState.isPaused) {
            // 继续播放
            resumeAudio(playerElement);
        } else {
            // 暂停播放
            pauseAudio(playerElement);
        }
        return;
    }

    // 停止其他正在播放的音频
    stopAllAudioPlayers();

    // 开始播放新音频
    startAudioPlayback(playerElement, base64Audio);
}

// ============== 开始播放音频 ==============
/**
 * 开始播放音频
 * @param {HTMLElement} playerElement - 播放器 DOM 元素
 * @param {string} base64Audio - base64 编码的音频数据
 */
async function startAudioPlayback(playerElement, base64Audio) {
    try {
        // 准备音频数据
        const wavBase64 = await prepareAudioData(base64Audio);
        const audioArray = decodeBase64Audio(wavBase64);
        const audioBlob = new Blob([audioArray], { type: 'audio/wav' });
        const audioUrl = URL.createObjectURL(audioBlob);

        // 创建 Audio 对象
        const audio = new Audio(audioUrl);
        audioPlayerState.currentPlayer = audio;
        audioPlayerState.currentPlayerElement = playerElement;
        audioPlayerState.isPaused = false;

        // 更新 UI 为播放状态
        updatePlayerUI(playerElement, 'playing');

        // 设置音频事件
        setupAudioEvents(audio, playerElement, audioUrl);

        // 开始播放
        await audio.play();

        // 启动进度更新
        startProgressUpdate(audio, playerElement);

    } catch (error) {
        console.error('[音频播放] 播放失败:', error);
        showError('播放失败: ' + error.message);
        updatePlayerUI(playerElement, 'stopped');
    }
}

// ============== 准备音频数据 ==============
/**
 * 准备音频数据，转换为 WAV 格式（如果需要）
 * @param {string} base64Audio - 原始 base64 音频数据
 * @returns {string} WAV 格式的 base64 音频数据
 */
async function prepareAudioData(base64Audio) {
    // 验证音频数据
    if (!base64Audio || typeof base64Audio !== 'string' || base64Audio.length === 0) {
        throw new Error('音频数据为空');
    }

    // 检查是否已经是 WAV 格式
    const isAlreadyWav = isValidWavBase64(base64Audio);

    if (isAlreadyWav) {
        return base64Audio;
    } else if (state.audioConfig.convertAudioBackend) {
        throw new Error('后端音频转换失败：收到的数据不是有效的 WAV 格式');
    } else {
        // 前端转换 PCM16 到 WAV
        return pcm16ToWavBase64(base64Audio);
    }
}

// ============== 解码 base64 音频 ==============
/**
 * 将 base64 音频数据解码为 Uint8Array
 * @param {string} base64Audio - base64 编码的音频数据
 * @returns {Uint8Array} 解码后的音频数据
 */
function decodeBase64Audio(base64Audio) {
    const audioBytes = atob(base64Audio);
    const audioArray = new Uint8Array(audioBytes.length);
    for (let i = 0; i < audioBytes.length; i++) {
        audioArray[i] = audioBytes.charCodeAt(i);
    }
    return audioArray;
}

// ============== 设置音频事件 ==============
/**
 * 设置音频播放事件监听
 * @param {HTMLAudioElement} audio - Audio 对象
 * @param {HTMLElement} playerElement - 播放器 DOM 元素
 * @param {string} audioUrl - 音频 URL
 */
function setupAudioEvents(audio, playerElement, audioUrl) {
    // 加载元数据
    audio.onloadedmetadata = () => {
        updateTimeDisplay(playerElement, 0, audio.duration);
    };

    // 播放结束
    audio.onended = () => {
        stopProgressUpdate();
        updatePlayerUI(playerElement, 'stopped');
        updateTimeDisplay(playerElement, 0, audio.duration);
        audioPlayerState.currentPlayer = null;
        audioPlayerState.currentPlayerElement = null;
        URL.revokeObjectURL(audioUrl);
    };

    // 播放错误
    audio.onerror = (error) => {
        console.error('[音频播放] 播放错误:', audio.error);
        stopProgressUpdate();
        updatePlayerUI(playerElement, 'stopped');
        showError('播放失败: ' + (audio.error?.message || '未知错误'));
        audioPlayerState.currentPlayer = null;
        audioPlayerState.currentPlayerElement = null;
        URL.revokeObjectURL(audioUrl);
    };
}

// ============== 更新播放器 UI ==============
/**
 * 更新播放器 UI 状态
 * @param {HTMLElement} playerElement - 播放器 DOM 元素
 * @param {string} state - 状态: 'playing', 'paused', 'stopped'
 */
function updatePlayerUI(playerElement, state) {
    const playButton = playerElement.querySelector('.audio-play-button');
    const player = playerElement.classList;

    player.remove('playing');

    switch (state) {
        case 'playing':
            player.add('playing');
            playButton.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M6 4h4v16H6V4zm8 0h4v16h-4V4z"/>
                </svg>
            `;
            playButton.title = '暂停';
            break;
        case 'paused':
            player.add('playing');
            playButton.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M8 5v14l11-7z"/>
                </svg>
            `;
            playButton.title = '继续';
            break;
        case 'stopped':
            playButton.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M8 5v14l11-7z"/>
                </svg>
            `;
            playButton.title = '播放';
            break;
    }
}

// ============== 启动进度更新 ==============
/**
 * 启动进度条更新
 * @param {HTMLAudioElement} audio - Audio 对象
 * @param {HTMLElement} playerElement - 播放器 DOM 元素
 */
function startProgressUpdate(audio, playerElement) {
    stopProgressUpdate();

    audioPlayerState.progressUpdateInterval = setInterval(() => {
        if (audio && !audio.paused) {
            updateProgress(playerElement, audio.currentTime, audio.duration);
        }
    }, 100);
}

// ============== 停止进度更新 ==============
function stopProgressUpdate() {
    if (audioPlayerState.progressUpdateInterval) {
        clearInterval(audioPlayerState.progressUpdateInterval);
        audioPlayerState.progressUpdateInterval = null;
    }
}

// ============== 更新进度条和时间显示 ==============
/**
 * 更新进度条和时间显示
 * @param {HTMLElement} playerElement - 播放器 DOM 元素
 * @param {number} currentTime - 当前播放时间（秒）
 * @param {number} duration - 音频总时长（秒）
 */
function updateProgress(playerElement, currentTime, duration) {
    const progressFill = playerElement.querySelector('.audio-progress-fill');
    const percentage = duration > 0 ? (currentTime / duration) * 100 : 0;
    progressFill.style.width = `${percentage}%`;
    updateTimeDisplay(playerElement, currentTime, duration);
}

// ============== 更新时间显示 ==============
/**
 * 更新时间显示
 * @param {HTMLElement} playerElement - 播放器 DOM 元素
 * @param {number} currentTime - 当前播放时间（秒）
 * @param {number} duration - 音频总时长（秒）
 */
function updateTimeDisplay(playerElement, currentTime, duration) {
    const timeDisplay = playerElement.querySelector('.audio-time-display');
    timeDisplay.textContent = `${formatTime(currentTime)} / ${formatTime(duration)}`;
}

// ============== 暂停播放 ==============
function pauseAudio(playerElement) {
    if (audioPlayerState.currentPlayer) {
        audioPlayerState.currentPlayer.pause();
        audioPlayerState.isPaused = true;
        updatePlayerUI(playerElement, 'paused');
    }
}

// ============== 继续播放 ==============
function resumeAudio(playerElement) {
    if (audioPlayerState.currentPlayer) {
        audioPlayerState.currentPlayer.play();
        audioPlayerState.isPaused = false;
        updatePlayerUI(playerElement, 'playing');
    }
}

// ============== 跳转播放位置 ==============
/**
 * 跳转到指定播放位置
 * @param {HTMLElement} playerElement - 播放器 DOM 元素
 * @param {MouseEvent} event - 点击事件
 */
function seekAudio(playerElement, event) {
    if (!audioPlayerState.currentPlayer || audioPlayerState.currentPlayerElement !== playerElement) {
        return;
    }

    const progressBar = playerElement.querySelector('.audio-progress-bar');
    const rect = progressBar.getBoundingClientRect();
    const clickX = event.clientX - rect.left;
    const percentage = Math.max(0, Math.min(1, clickX / rect.width));

    const audio = audioPlayerState.currentPlayer;
    if (audio.duration) {
        audio.currentTime = percentage * audio.duration;
        updateProgress(playerElement, audio.currentTime, audio.duration);
    }
}

// ============== 停止所有音频播放器 ==============
function stopAllAudioPlayers() {
    // 停止当前播放
    if (audioPlayerState.currentPlayer) {
        audioPlayerState.currentPlayer.pause();
        audioPlayerState.currentPlayer = null;
    }

    // 停止进度更新
    stopProgressUpdate();

    // 重置所有播放器 UI
    document.querySelectorAll('.audio-player').forEach(player => {
        updatePlayerUI(player, 'stopped');
        // 重置进度条
        const progressFill = player.querySelector('.audio-progress-fill');
        progressFill.style.width = '0%';
    });

    audioPlayerState.currentPlayerElement = null;
    audioPlayerState.isPaused = false;
}

// ============== 导出历史 ==============
async function exportHistory() {
    try {
        const response = await fetch('/export');
        if (!response.ok) {
            throw new Error('导出失败');
        }

        const data = await response.json();

        // 创建下载链接
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `voice-chat-export-${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
        URL.revokeObjectURL(url);

    } catch (error) {
        console.error('导出失败:', error);
        showError('导出失败: ' + error.message);
    }
}

// ============== 清空历史 ==============
async function clearHistory() {
    if (!confirm('确定要清空所有对话历史吗？')) {
        return;
    }

    try {
        const response = await fetch('/clear', {
            method: 'POST'
        });

        if (!response.ok) {
            throw new Error('清空失败');
        }

        // 重新加载历史
        elements.historyContainer.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">
                    <svg width="64" height="64" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M12 1C10.3431 1 9 2.34315 9 4V12C9 13.6569 10.3431 15 12 15C13.6569 15 15 13.6569 15 12V4C15 2.34315 13.6569 1 12 1Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M19 10V12C19 15.866 15.866 19 12 19C8.13401 19 5 15.866 5 12V10H3V12C3 16.5352 6.39291 20.2886 10.75 20.8976V23H13.25V20.8976C17.6071 20.2886 21 16.5352 21 12V10H19Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                </div>
                <h3>开始语音对话</h3>
                <p>按住下方按钮开始说话，AI 会以语音回复</p>
            </div>
        `;

    } catch (error) {
        console.error('清空历史失败:', error);
        showError('清空失败: ' + error.message);
    }
}

// ============== 工具函数 ==============
function blobToBase64(blob) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onloadend = () => {
            const base64 = reader.result.split(',')[1];
            resolve(base64);
        };
        reader.onerror = reject;
        reader.readAsDataURL(blob);
    });
}

function scrollToBottom() {
    elements.historyContainer.scrollTop = elements.historyContainer.scrollHeight;
}

function updateStatus(status) {
    // 使用新的状态指示器类名
    elements.statusIndicator.className = `status-indicator-compact ${status}`;

    // 新设计中状态指示器没有文字，只有颜色点
    // 可以通过 title 属性提供悬浮提示
    const statusTexts = {
        'online': '服务在线',
        'offline': '服务离线',
        'loading': '正在连接...'
    };

    elements.statusIndicator.title = statusTexts[status] || '未知状态';
}

function showError(message) {
    elements.errorToast.textContent = message;
    elements.errorToast.classList.add('show');

    // 根据消息类型决定是否播放错误音效
    // 对于提示性消息（如"已创建新会话"），不播放错误音效
    const isError = message.includes('失败') || message.includes('错误') || message.includes('无法');
    if (isError) {
        soundSystem.playError();
    }

    setTimeout(() => {
        elements.errorToast.classList.remove('show');
    }, 4000);
}

// ============== 侧边栏控制 ==============
function toggleSidebar() {
    state.sidebarOpen = !state.sidebarOpen;
    updateSidebarState();
}

function closeSidebar() {
    state.sidebarOpen = false;
    updateSidebarState();
    // 移除汉堡菜单的激活状态
    if (elements.hamburgerButton) {
        elements.hamburgerButton.classList.remove('active');
    }
}

function updateSidebarState() {
    if (state.sidebarOpen) {
        elements.sidebar.classList.add('show');
        elements.sidebarOverlay.classList.add('show');
    } else {
        elements.sidebar.classList.remove('show');
        elements.sidebarOverlay.classList.remove('show');
    }
}

/**
 * 防抖处理 resize 事件，避免频繁触发
 * @param {Function} func - 要防抖的函数
 * @param {number} wait - 等待时间（毫秒）
 * @returns {Function} 防抖后的函数
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * 处理窗口大小变化（已添加防抖）
 */
function handleResize() {
    // 大屏幕默认展开侧边栏，小屏幕默认收起
    if (window.innerWidth > 1024) {
        state.sidebarOpen = true;
    } else {
        state.sidebarOpen = false;
    }
    updateSidebarState();
}

// 防抖后的 resize 处理函数（200ms 延迟）
const debouncedHandleResize = debounce(handleResize, 200);

// ============== 设置面板控制 ==============
function openSettings() {
    elements.settingsPanel.classList.add('show');
}

function closeSettings() {
    elements.settingsPanel.classList.remove('show');
}

// ============== 会话管理 ==============

/**
 * 加载所有会话列表
 */
async function loadConversations() {
    if (state.conversationState.isLoadingConversations) return;

    state.conversationState.isLoadingConversations = true;

    try {
        const response = await fetch('/conversations');
        if (!response.ok) {
            throw new Error('加载会话失败');
        }

        const conversations = await response.json();
        state.conversationState.conversations = conversations;

        // 获取当前会话 ID
        await getCurrentConversation();

        // 渲染会话列表
        renderConversations();
    } catch (error) {
        console.error('加载会话失败:', error);
        showError('加载会话失败: ' + error.message);
    } finally {
        state.conversationState.isLoadingConversations = false;
    }
}

/**
 * 获取当前会话 ID
 */
async function getCurrentConversation() {
    try {
        const response = await fetch('/conversations/current');
        if (!response.ok) return;

        const data = await response.json();
        state.conversationState.currentConversationId = data.conversation_id;
    } catch (error) {
        console.error('获取当前会话失败:', error);
    }
}

/**
 * 渲染会话列表（按日期分组）
 */
function renderConversations() {
    const sidebarContent = document.getElementById('sidebarContent');
    if (!sidebarContent) return;

    const conversations = state.conversationState.conversations;

    // 没有会话时显示空状态
    if (conversations.length === 0) {
        sidebarContent.innerHTML = '<div class="empty-history" id="emptyConversations">暂无会话记录</div>';
        return;
    }

    // 按日期分组
    const grouped = groupConversationsByDate(conversations);

    // 生成 HTML
    let html = '';
    const dateLabels = {
        'today': '今天',
        'yesterday': '昨天',
        'week': '过去 7 天',
        'earlier': '更早'
    };

    for (const [group, items] of Object.entries(grouped)) {
        if (items.length > 0) {
            html += `
                <div class="sidebar-section">
                    <div class="sidebar-section-title">${dateLabels[group] || group}</div>
                    <div class="conversation-list">
            `;

            for (const conv of items) {
                const isActive = conv.id === state.conversationState.currentConversationId;
                const title = conv.title || '新对话';
                const activeClass = isActive ? 'active' : '';

                html += `
                    <div class="conversation-item ${activeClass}" data-id="${conv.id}">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path d="M21 15C21 15.5304 20.7893 16.0391 20.4142 16.4142C20.0391 16.7893 19.5304 17 19 17H7L3 21V5C3 4.46957 3.21071 3.96086 3.58579 3.58579C3.96086 3.21071 4.46957 3 5 3H19C19.5304 3 20.0391 3.21071 20.4142 3.58579C20.7893 3.96086 21 4.46957 21 5V15Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                        </svg>
                        <span class="conversation-title">${escapeHtml(title)}</span>
                        <button class="delete-conversation" data-id="${conv.id}" title="删除会话">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                            </svg>
                        </button>
                    </div>
                `;
            }

            html += `
                    </div>
                </div>
            `;
        }
    }

    sidebarContent.innerHTML = html;

    // 绑定点击事件
    bindConversationEvents();
}

/**
 * 按日期分组会话
 */
function groupConversationsByDate(conversations) {
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    const weekAgo = new Date(today);
    weekAgo.setDate(weekAgo.getDate() - 7);

    const groups = {
        today: [],
        yesterday: [],
        week: [],
        earlier: []
    };

    conversations.forEach(conv => {
        const updatedDate = new Date(conv.updated_at);
        const convDate = new Date(updatedDate.getFullYear(), updatedDate.getMonth(), updatedDate.getDate());

        if (convDate.getTime() === today.getTime()) {
            groups.today.push(conv);
        } else if (convDate.getTime() === yesterday.getTime()) {
            groups.yesterday.push(conv);
        } else if (convDate >= weekAgo) {
            groups.week.push(conv);
        } else {
            groups.earlier.push(conv);
        }
    });

    return groups;
}

/**
 * 绑定会话列表事件
 */
function bindConversationEvents() {
    // 会话项点击事件
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.addEventListener('click', (e) => {
            // 如果点击的是删除按钮，不触发切换
            if (e.target.closest('.delete-conversation')) {
                return;
            }

            const conversationId = item.dataset.id;
            switchToConversation(conversationId);
        });
    });

    // 删除按钮事件
    document.querySelectorAll('.delete-conversation').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const conversationId = btn.dataset.id;
            deleteConversation(conversationId);
        });
    });
}

/**
 * 切换到指定会话
 */
async function switchToConversation(conversationId) {
    try {
        const response = await fetch(`/conversations/${conversationId}/switch`, {
            method: 'POST'
        });

        if (!response.ok) {
            throw new Error('切换会话失败');
        }

        // 更新当前会话 ID
        state.conversationState.currentConversationId = conversationId;

        // 重新加载会话详情
        await loadConversationDetail(conversationId);

        // 更新会话列表的高亮状态
        renderConversations();

        // 移动端：关闭侧边栏
        if (window.innerWidth <= 1024) {
            closeSidebar();
        }
    } catch (error) {
        console.error('切换会话失败:', error);
        showError('切换会话失败: ' + error.message);
    }
}

/**
 * 加载会话详情（消息列表）
 */
async function loadConversationDetail(conversationId) {
    try {
        const response = await fetch(`/conversations/${conversationId}`);
        if (!response.ok) {
            throw new Error('加载会话详情失败');
        }

        const data = await response.json();

        // 更新系统提示词
        if (data.conversation.system_prompt) {
            setSystemPrompt(data.conversation.system_prompt);
        }

        // 清空并重新加载消息
        elements.historyContainer.innerHTML = '';

        if (data.messages && data.messages.length > 0) {
            // 使用 Promise 并行加载所有音频
            const messagePromises = data.messages.map(async msg => {
                let audioData = null;
                if (msg.audio_path) {
                    try {
                        // audio_path 格式: "data/audio/{conversation_id}/{filename}"
                        // 提取 conversation_id 和 filename
                        const pathParts = msg.audio_path.split('/');
                        const filename = pathParts[pathParts.length - 1];
                        const convId = pathParts[pathParts.length - 2];

                        // 调用 API 获取音频 base64
                        const audioResponse = await fetch(`/audio/${convId}/${filename}`);
                        if (audioResponse.ok) {
                            const audioJson = await audioResponse.json();
                            audioData = audioJson.audio;
                        } else {
                            console.warn('[历史音频] 加载失败:', msg.audio_path);
                        }
                    } catch (e) {
                        console.error('[历史音频] 加载异常:', e);
                    }
                }
                return { msg, audioData };
            });

            // 等待所有音频加载完成
            const messagesWithAudio = await Promise.all(messagePromises);

            // 添加到历史记录
            messagesWithAudio.forEach(({ msg, audioData }) => {
                addMessageToHistory(msg.role, msg.content || '', audioData);
            });

            scrollToBottom();
        } else {
            // 显示空状态
            elements.historyContainer.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">
                        <svg width="64" height="64" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path d="M12 1C10.3431 1 9 2.34315 9 4V12C9 13.6569 10.3431 15 12 15C13.6569 15 15 13.6569 15 12V4C15 2.34315 13.6569 1 12 1Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
                            <path d="M19 10V12C19 15.866 15.866 19 12 19C8.13401 19 5 15.866 5 12V10H3V12C3 16.5352 6.39291 20.2886 10.75 20.8976V23H13.25V20.8976C17.6071 20.2886 21 16.5352 21 12V10H19Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
                        </svg>
                    </div>
                    <h3>开始语音对话</h3>
                    <p>按住下方按钮开始说话，AI 会以语音回复</p>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载会话详情失败:', error);
        showError('加载会话详情失败: ' + error.message);
    }
}

/**
 * 创建新会话
 */
async function createNewConversation() {
    try {
        const response = await fetch('/conversations', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                title: null, // 使用默认标题
                system_prompt: state.systemPromptState.currentPrompt || null
            })
        });

        if (!response.ok) {
            throw new Error('创建会话失败');
        }

        const newConversation = await response.json();

        // 更新当前会话 ID
        state.conversationState.currentConversationId = newConversation.id;

        // 重新加载会话列表
        await loadConversations();

        // 清空消息显示
        elements.historyContainer.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">
                    <svg width="64" height="64" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M12 1C10.3431 1 9 2.34315 9 4V12C9 13.6569 10.3431 15 12 15C13.6569 15 15 13.6569 15 12V4C15 2.34315 13.6569 1 12 1Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M19 10V12C19 15.866 15.866 19 12 19C8.13401 19 5 15.866 5 12V10H3V12C3 16.5352 6.39291 20.2886 10.75 20.8976V23H13.25V20.8976C17.6071 20.2886 21 16.5352 21 12V10H19Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                </div>
                <h3>开始语音对话</h3>
                <p>按住下方按钮开始说话，AI 会以语音回复</p>
            </div>
        `;

        // 移动端：关闭侧边栏
        if (window.innerWidth <= 1024) {
            closeSidebar();
        }

        showError('已创建新会话');
    } catch (error) {
        console.error('创建会话失败:', error);
        showError('创建会话失败: ' + error.message);
    }
}

/**
 * 删除会话
 */
async function deleteConversation(conversationId) {
    // 如果是当前会话，需要确认
    if (conversationId === state.conversationState.currentConversationId) {
        if (!confirm('确定要删除当前会话吗？')) {
            return;
        }
    } else {
        if (!confirm('确定要删除该会话吗？')) {
            return;
        }
    }

    try {
        const response = await fetch(`/conversations/${conversationId}`, {
            method: 'DELETE'
        });

        if (!response.ok) {
            throw new Error('删除会话失败');
        }

        // 如果删除的是当前会话，需要切换到其他会话或创建新会话
        if (conversationId === state.conversationState.currentConversationId) {
            // 重新加载会话列表
            await loadConversations();

            // 检查是否还有其他会话
            if (state.conversationState.conversations.length > 0) {
                // 切换到第一个会话
                await switchToConversation(state.conversationState.conversations[0].id);
            } else {
                // 没有会话了，创建新会话
                await createNewConversation();
            }
        } else {
            // 重新加载会话列表
            await loadConversations();
        }

        showError('会话已删除');
    } catch (error) {
        console.error('删除会话失败:', error);
        showError('删除会话失败: ' + error.message);
    }
}

/**
 * HTML 转义工具函数
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============== 系统提示词组件控制 ==============

/**
 * 初始化系统提示词组件
 * 从 localStorage 加载保存的提示词，并更新 UI
 */
function initSystemPromptComponent() {
    // 从 localStorage 加载保存的提示词
    const savedPrompt = localStorage.getItem(state.systemPromptState.storageKey);
    if (savedPrompt) {
        state.systemPromptState.currentPrompt = savedPrompt;
    }

    // 同步到主输入框和设置面板
    elements.mainSystemPrompt.value = state.systemPromptState.currentPrompt;
    elements.systemPrompt.value = state.systemPromptState.currentPrompt;

    // 更新显示
    updatePromptDisplay();
    updatePromptExpandedState();
}

/**
 * 更新提示词显示（折叠状态的预览文本）
 */
function updatePromptDisplay() {
    const prompt = state.systemPromptState.currentPrompt;
    if (prompt && prompt.length > 0) {
        // 截取前 50 个字符作为预览
        const preview = prompt.length > 50 ? prompt.substring(0, 50) + '...' : prompt;
        elements.systemPromptPreview.textContent = preview;
    } else {
        elements.systemPromptPreview.textContent = '点击设置提示词...';
    }
}

/**
 * 更新提示词展开/折叠状态
 */
function updatePromptExpandedState() {
    if (state.systemPromptState.isExpanded) {
        elements.systemPromptCollapsed.classList.add('hidden');
        elements.systemPromptExpanded.classList.remove('hidden');
    } else {
        elements.systemPromptCollapsed.classList.remove('hidden');
        elements.systemPromptExpanded.classList.add('hidden');
    }
}

/**
 * 展开提示词
 */
function expandPrompt() {
    state.systemPromptState.isExpanded = true;
    updatePromptExpandedState();
}

/**
 * 折叠提示词
 */
function collapsePrompt() {
    state.systemPromptState.isExpanded = false;
    updatePromptExpandedState();
}

/**
 * 应用提示词到当前会话
 */
function applyPrompt() {
    const newPrompt = elements.mainSystemPrompt.value.trim();
    state.systemPromptState.currentPrompt = newPrompt;

    // 同步到设置面板
    elements.systemPrompt.value = newPrompt;

    // 保存到 localStorage
    savePromptToStorage();

    // 更新显示
    updatePromptDisplay();

    // 折叠组件
    collapsePrompt();

    // 显示确认提示
    if (newPrompt) {
        showError('系统提示词已更新');
    } else {
        showError('系统提示词已清空');
    }
}

/**
 * 提示词输入变化时的处理
 * 自动保存到 localStorage（实时保存）
 */
function onPromptInputChange() {
    const newValue = elements.mainSystemPrompt.value;
    // 暂存到状态，但不要立即更新 currentPrompt
    // currentPrompt 只在点击"确定"时更新
    localStorage.setItem(state.systemPromptState.storageKey + '_draft', newValue);
}

/**
 * 保存提示词到 localStorage
 */
function savePromptToStorage() {
    localStorage.setItem(state.systemPromptState.storageKey, state.systemPromptState.currentPrompt);
    // 清除草稿
    localStorage.removeItem(state.systemPromptState.storageKey + '_draft');
}

/**
 * 获取当前系统提示词
 * @returns {string} 当前系统提示词
 */
function getCurrentSystemPrompt() {
    return state.systemPromptState.currentPrompt || '';
}

/**
 * 设置系统提示词（供切换会话时使用）
 * @param {string} prompt - 要设置的提示词
 */
function setSystemPrompt(prompt) {
    state.systemPromptState.currentPrompt = prompt || '';
    elements.mainSystemPrompt.value = state.systemPromptState.currentPrompt;
    elements.systemPrompt.value = state.systemPromptState.currentPrompt;
    updatePromptDisplay();
    savePromptToStorage();
}

// ============== 启动应用 ==============
document.addEventListener('DOMContentLoaded', init);

// ============== 场景模式功能 ==============

/**
 * 加载场景信息
 */
async function loadScenario() {
    const scenarioData = sessionStorage.getItem('practiceScenario');
    if (scenarioData) {
        currentScenario = JSON.parse(scenarioData);
        displayScenarioBriefing(currentScenario);

        // 同步场景提示词到 UI（不保存到 localStorage，避免污染用户设置）
        const scenarioPromptPreview = generateScenarioPromptPreview(currentScenario);
        state.systemPromptState.currentPrompt = scenarioPromptPreview;
        elements.mainSystemPrompt.value = scenarioPromptPreview;
        elements.systemPrompt.value = scenarioPromptPreview;
        updatePromptDisplay();
    }
}

/**
 * 显示场景简报
 * @param {Object} scenario - 场景数据
 */
function displayScenarioBriefing(scenario) {
    // 在界面上显示场景信息
    const briefingHtml = `
        <div class="scenario-briefing">
            <h3>${scenario.title}</h3>
            <p class="briefing-setting">${scenario.setting}</p>
            <div class="briefing-roles">
                <div class="briefing-npc">
                    <strong>NPC:</strong> ${scenario.npc_name} (${scenario.npc_role})
                </div>
                <div class="briefing-player">
                    <strong>你扮演:</strong> ${scenario.player_role}
                </div>
            </div>
            <div class="briefing-goal">
                <strong>目标:</strong> ${scenario.primary_goal}
            </div>
            ${scenario.vocab_booster?.length > 0 ? `
                <div class="briefing-vocab">
                    <strong>词汇补给:</strong>
                    ${scenario.vocab_booster.map(v => {
                        // 兼容多种格式：字符串、对象数组（可能有 word 或其他属性）
                        let word;
                        if (typeof v === 'string') {
                            word = v;
                        } else if (v && typeof v === 'object') {
                            // 优先使用 word 属性，fallback 到其他可能的属性
                            word = v.word || v.term || v.vocabulary || v.name || JSON.stringify(v);
                        } else {
                            console.warn('[vocab_booster] 未知的词汇格式:', v);
                            word = String(v);
                        }
                        return `<span class="vocab-tag">${escapeHtml(word)}</span>`;
                    }).join('')}
                </div>
            ` : ''}
            <div class="briefing-luna">
                <strong>Luna:</strong> ${scenario.luna_briefing}
            </div>
        </div>
    `;

    // 插入到对话区域顶部
    const container = document.getElementById('historyContainer');
    if (container) {
        container.insertAdjacentHTML('afterbegin', briefingHtml);
    }
}

/**
 * 生成场景提示词预览文本（用于前端 UI 显示）
 * @param {Object} scenario - 场景数据
 * @returns {string} 场景提示词预览（简化版）
 */
function generateScenarioPromptPreview(scenario) {
    // 生成与后端 main.py:585-701 对应的提示词预览
    if (!scenario) {
        return '场景信息不可用';
    }

    const parts = [];

    parts.push(`【场景练习模式】`);
    parts.push(`场景: ${scenario.title || '未知场景'}`);
    parts.push(`设定: ${scenario.setting || '无'}`);

    if (scenario.atmosphere) {
        parts.push(`氛围: ${scenario.atmosphere}`);
    }

    parts.push(`---`);
    parts.push(`NPC: ${scenario.npc_name || '未知'} (${scenario.npc_role || '未知角色'})`);
    parts.push(`性格: ${scenario.npc_personality || '未知'}`);

    if (scenario.npc_speech_style) {
        parts.push(`说话风格: ${scenario.npc_speech_style}`);
    }

    parts.push(`---`);
    parts.push(`你扮演: ${scenario.player_role || '未知角色'}`);

    if (scenario.primary_goal) {
        parts.push(`目标: ${scenario.primary_goal}`);
    }

    return parts.join('\n');
}

/**
 * 发送场景对话请求
 * @param {string} audioBase64 - base64 编码的音频数据
 */
async function sendAudioForScenario(audioBase64) {
    if (!currentScenario) {
        showError('场景信息丢失，请重新开始');
        return;
    }

    try {
        const response = await fetch('/api/scenario-chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                audio_base64: audioBase64,
                scenario_id: currentScenario.scenario_id,
                audio_format: 'webm'
            })
        });

        if (!response.ok) {
            throw new Error(`请求失败: ${response.status}`);
        }

        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        // 使用 user_transcript 显示用户消息，fallback 到 "（语音消息）"
        const userMessage = data.user_transcript || '（语音消息）';
        addMessageToHistory('user', userMessage, null);
        scrollToBottom();

        // 检查是否有有效的音频数据
        const hasValidAudio = data.audio && typeof data.audio === 'string' && data.audio.length > 0;

        // 添加 AI 回复到历史
        addMessageToHistory('assistant', data.text || '（语音回复）', hasValidAudio ? data.audio : null);
        scrollToBottom();

        // 处理 Shadow Evaluator 的 HUD 反馈
        if (data.shadow_evaluation) {
            handleHUDFeedback(data.shadow_evaluation);
        }

    } catch (error) {
        console.error('场景对话请求失败:', error);
        showError('请求失败: ' + error.message);
    }
}

// ============== HUD 微光提示系统 ==============

/**
 * HUD 状态管理
 */
const hudState = {
    xpTotal: 0,
    cheatSheetItems: [],
    activePopups: []
};

/**
 * 处理 HUD 反馈
 * @param {Object} shadowEval - Shadow Evaluator 返回的评估数据
 */
function handleHUDFeedback(shadowEval) {
    // 获取 HUD 反馈数据
    const hudFeedback = shadowEval.hud_feedback || {};
    const xpGained = hudFeedback.xp_gained || shadowEval.xp_gained || 0;

    // 更新总经验值
    if (xpGained > 0) {
        hudState.xpTotal += xpGained;
        updateXPDisplay(hudState.xpTotal);
    }

    // 处理正向反馈（地道表达、目标达成等）
    const positiveFeedback = hudFeedback.positive_feedback || [];
    positiveFeedback.forEach((feedback, index) => {
        // 延迟显示，避免同时弹出多个
        setTimeout(() => {
            showPositiveFeedback(feedback);
        }, index * 800);
    });

    // 处理纠正提示（静默更新 Cheat Sheet）
    const corrections = hudFeedback.corrections || [];
    corrections.forEach(correction => {
        updateCheatSheet(correction);
    });

    // 处理 Cheat Sheet 静默更新
    const cheatSheetUpdates = hudFeedback.cheat_sheet_updates || [];
    cheatSheetUpdates.forEach(update => {
        addCheatSheetItem(update);
    });
}

/**
 * 显示正向反馈气泡（右上角微光提示）
 * @param {Object} feedback - 正向反馈数据
 */
function showPositiveFeedback(feedback) {
    // 获取或创建 HUD 容器
    let hudContainer = document.getElementById('hudContainer');
    if (!hudContainer) {
        hudContainer = createHUDContainer();
    }

    // 播放成功音效
    soundSystem.playSuccess();

    // 创建反馈气泡
    const bubble = document.createElement('div');
    bubble.className = 'hud-positive-bubble';
    bubble.innerHTML = `
        <div class="hud-bubble-icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z" fill="currentColor"/>
            </svg>
        </div>
        <div class="hud-bubble-content">
            <span class="hud-bubble-message">${escapeHtml(feedback.message)}</span>
            ${feedback.xp_bonus ? `<span class="hud-bubble-xp">+${feedback.xp_bonus} XP</span>` : ''}
        </div>
    `;

    hudContainer.appendChild(bubble);

    // 触发动画
    requestAnimationFrame(() => {
        bubble.classList.add('show');
    });

    // 3 秒后淡出
    setTimeout(() => {
        bubble.classList.add('fade-out');
        setTimeout(() => {
            bubble.remove();
        }, 500);
    }, 3000);
}

/**
 * 创建 HUD 容器
 * @returns {HTMLElement} HUD 容器元素
 */
function createHUDContainer() {
    const container = document.createElement('div');
    container.id = 'hudContainer';
    container.className = 'hud-container';
    document.body.appendChild(container);
    return container;
}

/**
 * 更新经验值显示
 * @param {number} totalXP - 总经验值
 */
function updateXPDisplay(totalXP) {
    // 查找或创建 XP 显示元素
    let xpDisplay = document.getElementById('xpDisplay');
    if (!xpDisplay) {
        xpDisplay = document.createElement('div');
        xpDisplay.id = 'xpDisplay';
        xpDisplay.className = 'xp-display';
        // 添加到顶部栏
        const topBar = document.querySelector('.top-bar');
        if (topBar) {
            topBar.appendChild(xpDisplay);
        }
    }

    xpDisplay.innerHTML = `
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z" fill="currentColor"/>
        </svg>
        <span>${totalXP} XP</span>
    `;
    xpDisplay.classList.add('updated');
    setTimeout(() => xpDisplay.classList.remove('updated'), 1000);
}

/**
 * 静默更新 Cheat Sheet（不打断对话流）
 * @param {Object} correction - 纠正提示数据
 */
function updateCheatSheet(correction) {
    // 添加到 Cheat Sheet 列表
    hudState.cheatSheetItems.push({
        type: correction.type,
        original: correction.original,
        suggestion: correction.suggestion,
        explanation: correction.explanation,
        timestamp: Date.now()
    });

    // 如果 Cheat Sheet 面板存在，静默更新
    let cheatSheet = document.getElementById('cheatSheet');
    if (!cheatSheet) {
        return; // 用户没有打开 Cheat Sheet，不创建
    }

    // 添加新条目（静默，不弹窗）
    const item = document.createElement('div');
    item.className = 'cheat-sheet-item new';
    item.innerHTML = `
        <div class="cheat-sheet-type">${escapeHtml(correction.type)}</div>
        <div class="cheat-sheet-original">${escapeHtml(correction.original)}</div>
        <div class="cheat-sheet-suggestion">${escapeHtml(correction.suggestion)}</div>
        ${correction.explanation ? `<div class="cheat-sheet-explanation">${escapeHtml(correction.explanation)}</div>` : ''}
    `;

    const content = cheatSheet.querySelector('.cheat-sheet-content');
    if (content) {
        content.insertBefore(item, content.firstChild);
        // 3 秒后移除 "new" 类
        setTimeout(() => item.classList.remove('new'), 3000);
    }
}

/**
 * 添加 Cheat Sheet 提示条目
 * @param {string} tip - 提示文本
 */
function addCheatSheetItem(tip) {
    hudState.cheatSheetItems.push({
        type: 'tip',
        tip: tip,
        timestamp: Date.now()
    });

    let cheatSheet = document.getElementById('cheatSheet');
    if (!cheatSheet) {
        return;
    }

    const item = document.createElement('div');
    item.className = 'cheat-sheet-item tip new';
    item.innerHTML = `
        <div class="cheat-sheet-type">Tip</div>
        <div class="cheat-sheet-tip">${escapeHtml(tip)}</div>
    `;

    const content = cheatSheet.querySelector('.cheat-sheet-content');
    if (content) {
        content.insertBefore(item, content.firstChild);
        setTimeout(() => item.classList.remove('new'), 3000);
    }
}

// ========================================
// 浮动导航交互
// ========================================

function initFloatingNav() {
    const floatingNav = document.getElementById('floatingNav');
    const floatingNavToggle = document.getElementById('floatingNavToggle');

    if (!floatingNav || !floatingNavToggle) return;

    // 点击按钮切换菜单
    floatingNavToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        floatingNav.classList.toggle('open');
    });

    // 点击菜单项后关闭菜单
    floatingNav.querySelectorAll('.floating-nav-item').forEach(item => {
        item.addEventListener('click', () => {
            floatingNav.classList.remove('open');
        });
    });

    // 点击外部关闭菜单
    document.addEventListener('click', (e) => {
        if (!floatingNav.contains(e.target)) {
            floatingNav.classList.remove('open');
        }
    });

    // ESC 键关闭菜单
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            floatingNav.classList.remove('open');
        }
    });
}
