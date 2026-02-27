// static/lobby.js
/** 口语练习大厅逻辑 */

// 状态管理
const state = {
    currentScenario: null,
    scenarios: [],
    isScenarioSaved: false  // 追踪当前场景是否已保存
};

// DOM 元素
const elements = {
    drawButton: document.getElementById('drawButton'),
    difficultySelect: document.getElementById('difficultySelect'),
    typeSelect: document.getElementById('typeSelect'),
    preferenceInput: document.getElementById('preferenceInput'),
    drawResult: document.getElementById('drawResult'),
    loadingState: document.getElementById('loadingState'),
    loadingDetail: document.getElementById('loadingDetail'),
    startPracticeBtn: document.getElementById('startPracticeBtn'),
    saveScenarioBtn: document.getElementById('saveScenarioBtn'),
    redrawBtn: document.getElementById('redrawBtn'),
    scenarioLibrary: document.getElementById('scenarioLibrary')
};

// 加载动画文案
const loadingMessages = [
    '分析偏好参数...',
    '构建场景框架...',
    '设计 NPC 性格...',
    '生成对话目标...',
    '准备词汇补给包...',
    'Luna 正在撰写简报...'
];

// Tab 切换
document.querySelectorAll('.nav-btn[data-tab]').forEach(btn => {
    btn.addEventListener('click', () => {
        const tab = btn.dataset.tab;

        // 更新按钮状态
        document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        // 显示对应内容
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
            content.classList.add('hidden');
        });
        document.getElementById(`${tab}Tab`).classList.remove('hidden');
        document.getElementById(`${tab}Tab`).classList.add('active');

        // 如果切换到场景库，刷新列表
        if (tab === 'library') {
            loadScenarioLibrary();
        }
    });
});

// 抽卡按钮点击
elements.drawButton.addEventListener('click', async () => {
    await drawScenario();
});

// 开始练习
elements.startPracticeBtn.addEventListener('click', async () => {
    if (state.currentScenario) {
        // 如果还没保存，先保存
        if (!state.isScenarioSaved) {
            await saveCurrentScenario();
        }
        // 将场景信息存储到 sessionStorage
        sessionStorage.setItem('practiceScenario', JSON.stringify(state.currentScenario));
        // 跳转到对话页面
        window.location.href = '/?mode=practice';
    }
});

// 保存按钮点击
elements.saveScenarioBtn.addEventListener('click', saveCurrentScenario);

// 重新抽卡
elements.redrawBtn.addEventListener('click', async () => {
    await drawScenario();
});

// 抽卡函数
async function drawScenario() {
    const difficulty = elements.difficultySelect.value;
    const type = elements.typeSelect.value;
    const preference = elements.preferenceInput.value;

    // 显示加载状态
    elements.drawResult.classList.add('hidden');
    elements.loadingState.classList.remove('hidden');
    elements.drawButton.disabled = true;

    // 播放加载动画
    let messageIndex = 0;
    const loadingInterval = setInterval(() => {
        elements.loadingDetail.textContent = loadingMessages[messageIndex % loadingMessages.length];
        messageIndex++;
    }, 800);

    try {
        const response = await fetch('/api/scenarios/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                preference: preference,
                difficulty: difficulty,
                scenario_type: type
            })
        });

        if (!response.ok) {
            throw new Error('生成场景失败');
        }

        const scenario = await response.json();
        state.currentScenario = scenario;

        // 显示结果
        displayScenarioCard(scenario);

        // 重置保存状态
        state.isScenarioSaved = false;
        updateSaveButton();

    } catch (error) {
        console.error('抽卡失败:', error);
        alert('抽卡失败，请检查网络连接和 API 配置');
    } finally {
        clearInterval(loadingInterval);
        elements.loadingState.classList.add('hidden');
        elements.drawButton.disabled = false;
    }
}

// 显示场景卡片
function displayScenarioCard(scenario) {
    document.getElementById('cardTitle').textContent = scenario.title;
    document.getElementById('cardSetting').textContent = scenario.setting;
    document.getElementById('cardDifficulty').textContent = getDifficultyText(scenario.difficulty_tier);
    document.getElementById('cardType').textContent = scenario.tags?.[0] || '日常';
    document.getElementById('npcName').textContent = `${scenario.npc_name} - ${scenario.npc_role}`;
    document.getElementById('playerRole').textContent = scenario.player_role;
    document.getElementById('primaryGoal').textContent = scenario.primary_goal;

    elements.drawResult.classList.remove('hidden');
}

// 更新保存按钮状态
function updateSaveButton() {
    const btn = elements.saveScenarioBtn;
    if (state.isScenarioSaved) {
        btn.textContent = '已保存 ✓';
        btn.disabled = true;
        btn.classList.add('saved');
    } else {
        btn.textContent = '保存到场景库';
        btn.disabled = false;
        btn.classList.remove('saved');
    }
}

// 保存场景到库
async function saveCurrentScenario() {
    if (!state.currentScenario || state.isScenarioSaved) {
        return;
    }

    try {
        const response = await fetch('/api/scenarios/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(state.currentScenario)
        });

        if (response.ok) {
            state.isScenarioSaved = true;
            updateSaveButton();
        } else {
            alert('保存失败，请重试');
        }
    } catch (error) {
        console.error('保存场景失败:', error);
        alert('保存失败，请检查网络连接');
    }
}

// 获取难度文本
function getDifficultyText(difficulty) {
    const map = {
        'beginner': '初级',
        'intermediate': '中级',
        'advanced': '高级'
    };
    return map[difficulty] || '中级';
}

// 加载场景库
async function loadScenarioLibrary() {
    try {
        const response = await fetch('/api/scenarios');
        const scenarios = await response.json();
        state.scenarios = scenarios;

        if (scenarios.length === 0) {
            elements.scenarioLibrary.innerHTML = '<div class="empty-library">暂无保存的场景，快去抽卡吧！</div>';
            return;
        }

        elements.scenarioLibrary.innerHTML = scenarios.map(scenario => `
            <div class="library-card" data-id="${scenario.scenario_id}">
                <div class="library-card-header">
                    <span class="library-card-difficulty">${getDifficultyText(scenario.difficulty_tier)}</span>
                    <span class="library-card-play-count">游玩 ${scenario.play_count} 次</span>
                </div>
                <h4 class="library-card-title">${scenario.title}</h4>
                <p class="library-card-setting">${scenario.setting}</p>
                <div class="library-card-actions">
                    <button class="play-btn" onclick="startScenario('${scenario.scenario_id}')">开始练习</button>
                    <button class="delete-btn" onclick="deleteScenario('${scenario.scenario_id}')">删除</button>
                </div>
            </div>
        `).join('');

    } catch (error) {
        console.error('加载场景库失败:', error);
    }
}

// 开始指定场景
window.startScenario = function(scenarioId) {
    const scenario = state.scenarios.find(s => s.scenario_id === scenarioId);
    if (scenario) {
        sessionStorage.setItem('practiceScenario', JSON.stringify(scenario));
        window.location.href = '/?mode=practice';
    }
};

// 删除场景
window.deleteScenario = async function(scenarioId) {
    if (!confirm('确定要删除这个场景吗？')) return;

    try {
        await fetch(`/api/scenarios/${scenarioId}`, { method: 'DELETE' });
        loadScenarioLibrary();
    } catch (error) {
        console.error('删除失败:', error);
    }
};

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', () => {
    // 初始化浮动导航
    initFloatingNav();
});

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
