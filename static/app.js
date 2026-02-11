/**
 * Voice Chat 前端逻辑
 * 处理录音、API 调用和 UI 更新
 */

// ============== 应用状态 ==============
const state = {
    isRecording: false,
    isProcessing: false,
    hasPermission: false,
    mediaRecorder: null,
    audioChunks: [],
    currentAudio: null,
    // 音频配置：后端是否转换音频格式
    audioConfig: {
        convertAudioBackend: true,
        audioFormat: 'wav'  // 'wav' 或 'pcm16'
    }
};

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
    errorToast: document.getElementById('errorToast')
};

// ============== 初始化 ==============
async function init() {
    try {
        // 检查服务状态
        await checkServiceHealth();

        // 请求麦克风权限
        await requestMicrophonePermission();

        // 加载对话历史
        await loadHistory();

        // 设置默认提示词
        const config = await fetchConfig();
        if (config.default_system_prompt) {
            elements.systemPrompt.value = config.default_system_prompt;
        }

        // 绑定事件
        bindEvents();

        // 更新状态为在线
        updateStatus('online');
    } catch (error) {
        console.error('初始化失败:', error);
        showError('初始化失败: ' + error.message);
        updateStatus('offline');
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
        console.log('服务状态:', data);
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
        console.log('[配置] 后端音频转换:', state.audioConfig.convertAudioBackend);
        console.log('[配置] 音频格式:', state.audioConfig.audioFormat);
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

    // 导出按钮
    elements.exportButton.addEventListener('click', exportHistory);

    // 清空按钮
    elements.clearButton.addEventListener('click', clearHistory);
}

// ============== 录音功能 ==============
async function startRecording() {
    if (!state.hasPermission || state.isProcessing) return;

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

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

        // 更新 UI
        elements.recordButton.classList.add('recording');
        elements.recordButton.querySelector('.record-text').textContent = '松开发送';
        elements.recordStatus.textContent = '正在录音...';
    } catch (error) {
        console.error('开始录音失败:', error);
        showError('开始录音失败: ' + error.message);
    }
}

function stopRecording() {
    if (!state.isRecording) return;

    state.isRecording = false;

    // 停止录音
    if (state.mediaRecorder && state.mediaRecorder.state !== 'inactive') {
        state.mediaRecorder.stop();

        state.mediaRecorder.onstop = async () => {
            // 停止所有轨道
            state.mediaRecorder.stream.getTracks().forEach(track => track.stop());

            // 处理录音
            await processRecording();
        };
    }

    // 更新 UI
    elements.recordButton.classList.remove('recording');
    elements.recordButton.querySelector('.record-text').textContent = '按住说话';
}

function cancelRecording() {
    if (state.isRecording) {
        state.isRecording = false;

        if (state.mediaRecorder) {
            state.mediaRecorder.stream.getTracks().forEach(track => track.stop());
        }

        elements.recordButton.classList.remove('recording');
        elements.recordButton.querySelector('.record-text').textContent = '按住说话';
        elements.recordStatus.textContent = '录音已取消';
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

        // 发送到服务器
        await sendChatRequest(base64Audio);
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
        // 添加用户消息到历史
        addMessageToHistory('user', '（语音消息）', null);
        scrollToBottom();

        const requestBody = {
            audio: base64Audio,
            format: 'webm'
        };

        // 添加自定义系统提示词
        const customPrompt = elements.systemPrompt.value.trim();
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

        console.log('[聊天调试] 响应数据:', data);
        console.log('[聊天调试] 音频数据类型:', typeof data.audio);
        console.log('[聊天调试] 音频数据长度:', data.audio ? data.audio.length : 0);
        console.log('[聊天调试] 音频数据前100字符:', data.audio ? data.audio.substring(0, 100) : 'N/A');

        if (data.error) {
            throw new Error(data.error);
        }

        // 检查是否有有效的音频数据
        // 注意: 空字符串、null、undefined 都被视为无效
        const hasValidAudio = data.audio && typeof data.audio === 'string' && data.audio.length > 0;
        console.log('[聊天调试] 是否有有效音频:', hasValidAudio);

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

    // 添加播放按钮（如果有音频）
    if (audioData) {
        console.log('[音频调试] 收到音频数据，类型:', typeof audioData, '长度:', audioData ? audioData.length : 0);
        const playButton = document.createElement('button');
        playButton.className = 'play-audio-button';
        playButton.innerHTML = `
            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                <path d="M8 5v14l11-7z"/>
            </svg>
            播放
        `;

        playButton.addEventListener('click', () => playAudio(audioData, playButton));
        meta.appendChild(playButton);
    } else {
        console.log('[音频调试] 没有音频数据，audioData:', audioData);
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

// ============== 播放音频 ==============
function playAudio(base64Audio, button) {
    console.log('[播放音频] 开始播放流程，音频数据长度:', base64Audio ? base64Audio.length : 0);
    console.log('[播放音频] 后端转换配置:', state.audioConfig.convertAudioBackend);
    console.log('[播放音频] 音频格式:', state.audioConfig.audioFormat);

    // 停止当前播放
    if (state.currentAudio) {
        console.log('[播放音频] 停止当前播放');
        state.currentAudio.pause();
        state.currentAudio = null;

        // 重置所有播放按钮
        document.querySelectorAll('.play-audio-button').forEach(btn => {
            btn.classList.remove('playing');
            btn.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M8 5v14l11-7z"/>
                </svg>
                播放
            `;
        });
    }

    // 验证音频数据
    if (!base64Audio || typeof base64Audio !== 'string' || base64Audio.length === 0) {
        console.error('[播放音频] 音频数据无效:', base64Audio);
        showError('音频数据为空');
        return;
    }

    console.log('[播放音频] 原始音频数据长度:', base64Audio.length);
    console.log('[播放音频] 原始音频数据前100字符:', base64Audio.substring(0, 100));

    // 解码并播放
    try {
        let wavBase64;

        // 首先检查数据是否已经是有效的 WAV 格式
        const isAlreadyWav = isValidWavBase64(base64Audio);
        console.log('[播放音频] 是否已为 WAV 格式:', isAlreadyWav);

        // 检查后端是否已经转换为 WAV
        if (isAlreadyWav) {
            // 数据已经是有效的 WAV 格式，直接使用
            console.log('[播放音频] 使用已有的 WAV 数据');
            wavBase64 = base64Audio;
        } else if (state.audioConfig.convertAudioBackend) {
            // 后端配置为转换，但数据不是 WAV - 可能是转换失败
            console.error('[播放音频] 后端配置为转换音频，但收到的不是有效 WAV 格式');
            console.error('[播放音频] 数据前缀:', base64Audio.substring(0, 20));
            throw new Error('后端音频转换失败：收到的数据不是有效的 WAV 格式');
        } else {
            // 需要前端转换 PCM16 到 WAV
            console.log('[播放音频] 前端转换 PCM16 到 WAV');
            wavBase64 = pcm16ToWavBase64(base64Audio);
        }

        console.log('[播放音频] WAV 数据长度:', wavBase64.length);

        // 验证 WAV 头（安全检查）
        const audioBytes = atob(wavBase64);
        const headerBytes = [];
        for (let i = 0; i < Math.min(12, audioBytes.length); i++) {
            headerBytes.push(audioBytes.charCodeAt(i));
        }
        console.log('[播放音频] WAV 头部 (前12字节):', headerBytes);

        // 再次验证 RIFF/WAVE 标识
        if (audioBytes.substring(0, 4) !== 'RIFF' || audioBytes.substring(8, 12) !== 'WAVE') {
            throw new Error('WAV 文件头无效: 缺少 RIFF/WAVE 标识');
        }
        console.log('[播放音频] WAV 头验证通过');

        const audioArray = new Uint8Array(audioBytes.length);
        for (let i = 0; i < audioBytes.length; i++) {
            audioArray[i] = audioBytes.charCodeAt(i);
        }

        const audioBlob = new Blob([audioArray], { type: 'audio/wav' });
        const audioUrl = URL.createObjectURL(audioBlob);
        console.log('[播放音频] Blob URL:', audioUrl);
        console.log('[播放音频] Blob 大小:', audioBlob.size, '字节');

        const audio = new Audio(audioUrl);
        state.currentAudio = audio;

        button.classList.add('playing');
        button.innerHTML = `
            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                <path d="M6 4h4v16H6V4zm8 0h4v16h-4V4z"/>
            </svg>
            播放中
        `;

        // 设置加载完成事件
        audio.onloadedmetadata = () => {
            console.log('[播放音频] 音频元数据加载完成，时长:', audio.duration, '秒');
        };

        audio.onloadeddata = () => {
            console.log('[播放音频] 音频数据加载完成');
        };

        audio.onended = () => {
            console.log('[播放音频] 播放结束');
            button.classList.remove('playing');
            button.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M8 5v14l11-7z"/>
                </svg>
                播放
            `;
            URL.revokeObjectURL(audioUrl);
            state.currentAudio = null;
        };

        audio.onerror = (error) => {
            console.error('[播放音频] Audio 元素错误:', error);
            console.error('[播放音频] Audio error 详细:', audio.error);
            console.error('[播放音频] Audio code:', audio.error ? audio.error.code : 'N/A');
            button.classList.remove('playing');
            showError(`播放失败: ${audio.error ? audio.error.message : '未知错误'}`);
            URL.revokeObjectURL(audioUrl);
            state.currentAudio = null;
        };

        console.log('[播放音频] 调用 audio.play()');
        audio.play().then(() => {
            console.log('[播放音频] 播放成功');
        }).catch(error => {
            console.error('[播放音频] play() 失败:', error);
            console.error('[播放音频] play() 错误名称:', error.name);
            console.error('[播放音频] play() 错误消息:', error.message);
            button.classList.remove('playing');
            showError('播放失败: ' + error.message);
            URL.revokeObjectURL(audioUrl);
            state.currentAudio = null;
        });
    } catch (error) {
        console.error('[播放音频] 解码音频失败:', error);
        console.error('[播放音频] 错误堆栈:', error.stack);
        showError('解码音频失败: ' + error.message);
    }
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
                <p>开始对话吧！按住按钮说话。</p>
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
    elements.statusIndicator.className = `status-indicator ${status}`;

    const statusTexts = {
        'online': '服务在线',
        'offline': '服务离线',
        'loading': '正在连接...'
    };

    elements.statusText.textContent = statusTexts[status] || '未知状态';
}

function showError(message) {
    elements.errorToast.textContent = message;
    elements.errorToast.classList.add('show');

    setTimeout(() => {
        elements.errorToast.classList.remove('show');
    }, 4000);
}

// ============== 启动应用 ==============
document.addEventListener('DOMContentLoaded', init);
