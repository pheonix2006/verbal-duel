// gallery.js - 黑话手册图鉴前端逻辑

class GalleryApp {
    constructor() {
        this.phrases = [];
        this.statistics = {};
        this.filters = {
            difficulty: '',
            mastered: '',
            tags: '',
            source_scenario: ''
        };

        this.init();
    }

    init() {
        this.bindEvents();
        this.loadStatistics();
        this.loadPhrases();
    }

    bindEvents() {
        // 筛选器事件
        document.getElementById('difficultyFilter')?.addEventListener('change', (e) => {
            this.filters.difficulty = e.target.value;
            this.loadPhrases();
        });

        document.getElementById('masteredFilter')?.addEventListener('change', (e) => {
            this.filters.mastered = e.target.value;
            this.loadPhrases();
        });

        document.getElementById('tagFilter')?.addEventListener('change', (e) => {
            this.filters.tags = e.target.value;
            this.loadPhrases();
        });

        document.getElementById('scenarioFilter')?.addEventListener('change', (e) => {
            this.filters.source_scenario = e.target.value;
            this.loadPhrases();
        });

        document.getElementById('resetFilters')?.addEventListener('click', () => {
            this.resetFilters();
        });

        // 添加词汇表单事件
        document.getElementById('toggleAddForm')?.addEventListener('click', () => {
            this.toggleAddForm();
        });

        document.getElementById('cancelAdd')?.addEventListener('click', () => {
            this.hideAddForm();
        });

        document.getElementById('addPhraseForm')?.addEventListener('submit', (e) => {
            e.preventDefault();
            this.addNewPhrase();
        });

        // 模态框事件
        document.getElementById('modalOverlay')?.addEventListener('click', () => {
            this.closeModal();
        });

        document.getElementById('modalClose')?.addEventListener('click', () => {
            this.closeModal();
        });
    }

    async loadStatistics() {
        try {
            const response = await fetch('/api/phrases/statistics');
            if (response.ok) {
                this.statistics = await response.json();
                this.renderStatistics();
            }
        } catch (error) {
            console.error('加载统计信息失败:', error);
        }
    }

    renderStatistics() {
        document.getElementById('totalCount').textContent = this.statistics.total_count || 0;
        document.getElementById('masteredCount').textContent = this.statistics.mastered_count || 0;
        document.getElementById('pendingCount').textContent = this.statistics.pending_count || 0;
        document.getElementById('totalPractice').textContent = this.statistics.total_practice_count || 0;

        // 更新筛选器中的标签选项
        this.updateTagOptions();
        this.updateScenarioOptions();
    }

    updateTagOptions() {
        const tagSelect = document.getElementById('tagFilter');
        if (!tagSelect) return;

        // 保存当前选择
        const currentValue = tagSelect.value;

        // 清空选项（保留"全部"）
        tagSelect.innerHTML = '<option value="">全部</option>';

        // 添加标签选项
        const tags = this.statistics.tag_breakdown || {};
        Object.keys(tags).forEach(tag => {
            const option = document.createElement('option');
            option.value = tag;
            option.textContent = `${tag} (${tags[tag]})`;
            tagSelect.appendChild(option);
        });

        // 恢复选择
        tagSelect.value = currentValue;
    }

    updateScenarioOptions() {
        const scenarioSelect = document.getElementById('scenarioFilter');
        if (!scenarioSelect) return;

        // 保存当前选择
        const currentValue = scenarioSelect.value;

        // 清空选项（保留"全部"）
        scenarioSelect.innerHTML = '<option value="">全部</option>';

        // 添加场景选项
        const scenarios = this.statistics.scenario_breakdown || {};
        Object.keys(scenarios).forEach(title => {
            const option = document.createElement('option');
            option.value = title;
            option.textContent = `${title} (${scenarios[title]})`;
            scenarioSelect.appendChild(option);
        });

        // 恢复选择
        scenarioSelect.value = currentValue;
    }

    async loadPhrases() {
        try {
            const params = new URLSearchParams();
            if (this.filters.difficulty) params.append('difficulty', this.filters.difficulty);
            if (this.filters.mastered !== '') params.append('mastered', this.filters.mastered);
            if (this.filters.tags) params.append('tags', this.filters.tags);
            if (this.filters.source_scenario) params.append('source_scenario', this.filters.source_scenario);

            const response = await fetch(`/api/phrases?${params}`);
            if (response.ok) {
                this.phrases = await response.json();
                this.renderPhrases();
            }
        } catch (error) {
            console.error('加载词汇失败:', error);
        }
    }

    renderPhrases() {
        const grid = document.getElementById('phrasesGrid');
        if (!grid) return;

        if (this.phrases.length === 0) {
            grid.innerHTML = `
                <div class="empty-gallery">
                    <div class="empty-icon">📖</div>
                    <h3>图鉴还是空的</h3>
                    <p>在对话中使用地道表达，系统会自动收集到图鉴中。</p>
                    <a href="/" class="start-practice-btn">开始练习</a>
                </div>
            `;
            return;
        }

        grid.innerHTML = this.phrases.map(phrase => this.createPhraseCard(phrase)).join('');
    }

    createPhraseCard(phrase) {
        const difficultyClass = phrase.difficulty || 'intermediate';
        const masteredClass = phrase.mastered ? 'mastered' : '';
        const masteredBadge = phrase.mastered ? '<span class="mastered-badge">✓ 已掌握</span>' : '';

        // 进度条
        const progressPercent = Math.min(100, (phrase.practice_count / 5) * 100);

        // 标签
        const tagsHtml = (phrase.tags || []).map(tag =>
            `<span class="phrase-tag">${tag}</span>`
        ).join('');

        return `
            <div class="phrase-card ${difficultyClass} ${masteredClass}" data-id="${phrase.entry_id}">
                <div class="phrase-card-inner">
                    <div class="phrase-card-front">
                        <div class="phrase-header">
                            <span class="phrase-difficulty">${this.getDifficultyLabel(phrase.difficulty)}</span>
                            ${masteredBadge}
                        </div>
                        <h3 class="phrase-text">${this.escapeHtml(phrase.phrase)}</h3>
                        <p class="phrase-meaning">${this.escapeHtml(phrase.meaning)}</p>
                        <div class="phrase-tags">${tagsHtml}</div>
                        <div class="phrase-progress">
                            <div class="progress-bar">
                                <div class="progress-fill" style="width: ${progressPercent}%"></div>
                            </div>
                            <span class="progress-text">${phrase.practice_count}/5 练习</span>
                        </div>
                    </div>
                    <div class="phrase-card-back">
                        <h4>例句</h4>
                        <p class="phrase-example">"${this.escapeHtml(phrase.example)}"</p>
                        <h4>使用场景</h4>
                        <p class="phrase-context">${this.escapeHtml(phrase.context)}</p>
                        ${phrase.source_scenario_title ? `<p class="phrase-source">来自: ${this.escapeHtml(phrase.source_scenario_title)}</p>` : ''}
                        <div class="phrase-actions">
                            <button class="action-btn practice-btn" onclick="app.practicePhrase('${phrase.entry_id}')">
                                <span>💪 练习</span>
                            </button>
                            ${!phrase.mastered ? `<button class="action-btn master-btn" onclick="app.markMastered('${phrase.entry_id}')">标记掌握</button>` : ''}
                            <button class="action-btn delete-btn" onclick="app.deletePhrase('${phrase.entry_id}')">删除</button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    getDifficultyLabel(difficulty) {
        const labels = {
            'beginner': '初级',
            'intermediate': '中级',
            'advanced': '高级'
        };
        return labels[difficulty] || '中级';
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text || '';
        return div.innerHTML;
    }

    async practicePhrase(entryId) {
        try {
            const response = await fetch(`/api/phrases/${entryId}/practice`, {
                method: 'POST'
            });

            if (response.ok) {
                await this.loadPhrases();
                await this.loadStatistics();
            } else {
                console.error('练习失败');
            }
        } catch (error) {
            console.error('练习失败:', error);
        }
    }

    async markMastered(entryId) {
        try {
            const response = await fetch(`/api/phrases/${entryId}/master`, {
                method: 'POST'
            });

            if (response.ok) {
                await this.loadPhrases();
                await this.loadStatistics();
            } else {
                console.error('标记失败');
            }
        } catch (error) {
            console.error('标记失败:', error);
        }
    }

    async deletePhrase(entryId) {
        if (!confirm('确定要删除这个词汇吗？')) {
            return;
        }

        try {
            const response = await fetch(`/api/phrases/${entryId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                await this.loadPhrases();
                await this.loadStatistics();
            } else {
                console.error('删除失败');
            }
        } catch (error) {
            console.error('删除失败:', error);
        }
    }

    resetFilters() {
        this.filters = {
            difficulty: '',
            mastered: '',
            tags: '',
            source_scenario: ''
        };

        document.getElementById('difficultyFilter').value = '';
        document.getElementById('masteredFilter').value = '';
        document.getElementById('tagFilter').value = '';
        document.getElementById('scenarioFilter').value = '';

        this.loadPhrases();
    }

    toggleAddForm() {
        const form = document.getElementById('addPhraseForm');
        const btn = document.getElementById('toggleAddForm');

        if (form.classList.contains('hidden')) {
            form.classList.remove('hidden');
            btn.classList.add('hidden');
        }
    }

    hideAddForm() {
        const form = document.getElementById('addPhraseForm');
        const btn = document.getElementById('toggleAddForm');

        form.classList.add('hidden');
        btn.classList.remove('hidden');
        form.reset();
    }

    async addNewPhrase() {
        const phrase = document.getElementById('newPhrase').value.trim();
        const meaning = document.getElementById('newMeaning').value.trim();
        const example = document.getElementById('newExample').value.trim();
        const context = document.getElementById('newContext').value.trim();
        const difficulty = document.getElementById('newDifficulty').value;
        const tags = document.getElementById('newTags').value.split(',').map(t => t.trim()).filter(t => t);

        if (!phrase || !meaning || !example) {
            alert('请填写必填字段（表达、含义、例句）');
            return;
        }

        try {
            const response = await fetch('/api/phrases', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    phrase,
                    meaning,
                    example,
                    context,
                    difficulty,
                    tags,
                    source_scenario: 'manual',
                    source_scenario_title: '手动添加'
                })
            });

            if (response.ok) {
                this.hideAddForm();
                await this.loadPhrases();
                await this.loadStatistics();
            } else {
                alert('添加失败，请重试');
            }
        } catch (error) {
            console.error('添加失败:', error);
            alert('添加失败，请重试');
        }
    }

    openModal(phrase) {
        const modal = document.getElementById('phraseModal');
        const body = document.getElementById('modalBody');

        body.innerHTML = `
            <h2 class="modal-title">${this.escapeHtml(phrase.phrase)}</h2>
            <div class="modal-details">
                <div class="detail-row">
                    <span class="detail-label">含义：</span>
                    <span class="detail-value">${this.escapeHtml(phrase.meaning)}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">例句：</span>
                    <span class="detail-value">"${this.escapeHtml(phrase.example)}"</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">场景：</span>
                    <span class="detail-value">${this.escapeHtml(phrase.context)}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">难度：</span>
                    <span class="detail-value">${this.getDifficultyLabel(phrase.difficulty)}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">练习次数：</span>
                    <span class="detail-value">${phrase.practice_count} 次</span>
                </div>
                ${phrase.source_scenario_title ? `
                <div class="detail-row">
                    <span class="detail-label">来源：</span>
                    <span class="detail-value">${this.escapeHtml(phrase.source_scenario_title)}</span>
                </div>
                ` : ''}
            </div>
            <div class="modal-actions">
                <button class="modal-btn primary" onclick="app.practicePhrase('${phrase.entry_id}'); app.closeModal();">
                    💪 练习
                </button>
                ${!phrase.mastered ? `
                <button class="modal-btn secondary" onclick="app.markMastered('${phrase.entry_id}'); app.closeModal();">
                    ✓ 标记掌握
                </button>
                ` : ''}
                <button class="modal-btn danger" onclick="app.deletePhrase('${phrase.entry_id}'); app.closeModal();">
                    删除
                </button>
            </div>
        `;

        modal.classList.remove('hidden');
    }

    closeModal() {
        const modal = document.getElementById('phraseModal');
        modal.classList.add('hidden');
    }
}

// 初始化应用
const app = new GalleryApp();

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

// 初始化浮动导航
initFloatingNav();
