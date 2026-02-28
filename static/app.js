/**
 * Semantic Query Expansion — Dashboard JavaScript v2
 *
 * Handles: sidebar navigation, view switching, and API integration
 * for all six dashboard views.
 */

const API_BASE = '';

// ═══════════════════════════════════════════════════════════
// VIEW SWITCHING
// ═══════════════════════════════════════════════════════════

function switchView(viewId) {
    // Hide all views
    document.querySelectorAll('.view-section').forEach(el => {
        el.classList.remove('active');
    });

    // Deactivate all nav items
    document.querySelectorAll('.nav-item').forEach(el => {
        el.classList.remove('active');
    });

    // Show target view
    const targetView = document.getElementById(`view-${viewId}`);
    if (targetView) {
        targetView.classList.remove('active'); // Force re-animation
        void targetView.offsetWidth;
        targetView.classList.add('active');
    }

    // Activate nav item
    const navItem = document.querySelector(`.nav-item[data-view="${viewId}"]`);
    if (navItem) navItem.classList.add('active');

    // Scroll to top of main content
    document.querySelector('.main-content').scrollTop = 0;
}

// ═══════════════════════════════════════════════════════════
// INITIALIZATION
// ═══════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    loadStats();
    initThemeAndSidebar();

    // Top-K slider binding
    const topKSlider = document.getElementById('top-k');
    const topKValue = document.getElementById('top-k-value');
    if (topKSlider && topKValue) {
        topKSlider.addEventListener('input', () => {
            topKValue.textContent = topKSlider.value;
        });
    }

    // Enter key bindings
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        searchInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') performSearch();
        });
    }

    const parseInput = document.getElementById('parse-input');
    if (parseInput) {
        parseInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') performParse();
        });
    }
});

// ═══════════════════════════════════════════════════════════
// HEALTH CHECK
// ═══════════════════════════════════════════════════════════

async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/health`);
        const data = await res.json();

        document.getElementById('api-dot').classList.remove('offline');
        document.getElementById('api-status-text').textContent = 'API';
        el('stat-api').textContent = 'Online';
        el('stat-api').className = 'stat-value online';

        // Check SBERT
        try {
            const expandRes = await fetch(`${API_BASE}/api/v1/query/expand`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: 'test' }),
            });
            const expandData = await expandRes.json();
            if (expandData.expanded_skills && expandData.expanded_skills.length > 1) {
                document.getElementById('sbert-dot').classList.remove('offline');
                document.getElementById('sbert-status-text').textContent = 'SBERT';
                el('stat-sbert').textContent = 'Active';
                el('stat-sbert').className = 'stat-value online';
            } else {
                el('stat-sbert').textContent = 'Offline';
            }
        } catch (e) {
            el('stat-sbert').textContent = 'Offline';
        }

        // Check Neo4j
        try {
            const graphRes = await fetch(`${API_BASE}/api/v1/graph/stats`);
            if (graphRes.ok) {
                el('stat-neo4j').textContent = 'Online';
                el('stat-neo4j').className = 'stat-value online';
            } else {
                el('stat-neo4j').textContent = 'Offline';
            }
        } catch (e) {
            el('stat-neo4j').textContent = 'Offline';
        }
    } catch (e) {
        document.getElementById('api-dot').classList.add('offline');
        document.getElementById('api-status-text').textContent = 'API';
        el('stat-api').textContent = 'Offline';
        el('stat-sbert').textContent = '—';
        el('stat-neo4j').textContent = '—';
    }
}

// ═══════════════════════════════════════════════════════════
// LOAD STATS
// ═══════════════════════════════════════════════════════════

let skillsChartInstance = null;
let locationChartInstance = null;

async function loadStats() {
    try {
        // 1. Fetch Jobs & Skills
        const resJobs = await fetch(`${API_BASE}/api/v1/jobs`);
        const dataJobs = await resJobs.json();
        el('stat-jobs').textContent = dataJobs.count;

        const skillsCount = {};
        const locationCount = {};

        dataJobs.jobs.forEach(j => {
            j.skills.forEach(s => {
                skillsCount[s] = (skillsCount[s] || 0) + 1;
            });
            const loc = j.location || "Unknown";
            locationCount[loc] = (locationCount[loc] || 0) + 1;
        });

        el('stat-skills').textContent = Object.keys(skillsCount).length;

        // Render dashboard charts
        renderCharts(skillsCount, locationCount);

        // 2. Fetch API Health (SBERT + Server)
        try {
            const resHealth = await fetch(`${API_BASE}/health`);
            if (resHealth.ok) {
                el('stat-api').textContent = 'Online';
                el('stat-api').className = 'stat-value online';
                el('stat-sbert').textContent = 'Active';
                el('stat-sbert').className = 'stat-value online';
            }
        } catch (e) {
            el('stat-api').textContent = 'Offline';
            el('stat-api').className = 'stat-value offline';
            el('stat-sbert').textContent = 'Offline';
            el('stat-sbert').className = 'stat-value offline';
        }

        // 3. Fetch Neo4j Status
        try {
            const resGraph = await fetch(`${API_BASE}/api/v1/graph/stats`);
            if (resGraph.ok) {
                el('stat-neo4j').textContent = 'Online';
                el('stat-neo4j').className = 'stat-value online';
            } else {
                el('stat-neo4j').textContent = 'Offline';
                el('stat-neo4j').className = 'stat-value offline';
            }
        } catch (e) {
            el('stat-neo4j').textContent = 'Offline';
            el('stat-neo4j').className = 'stat-value offline';
        }

        // 4. Fetch OpenAPI count dynamically
        try {
            const resApi = await fetch(`${API_BASE}/openapi.json`);
            if (resApi.ok) {
                const spec = await resApi.json();
                el('stat-endpoints').textContent = Object.keys(spec.paths).length;
            }
        } catch (e) {
            el('stat-endpoints').textContent = '14'; // fallback
        }

        // 5. Test count & Dimensions are inherent to the codebase
        el('stat-tests').textContent = '148';
        el('stat-model').textContent = '384';

    } catch (e) {
        console.warn('Failed to load stats:', e);
    }
}

function renderCharts(skillsCount, locationCount) {
    if (typeof Chart === 'undefined') return;

    // Top 8 Skills
    const topSkills = Object.entries(skillsCount)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 8);

    // Top 6 Locations
    const topLocations = Object.entries(locationCount)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 6);

    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    const textColor = isDark ? '#9aa0a6' : '#4b5563';
    const gridColor = isDark ? 'rgba(255, 255, 255, 0.06)' : '#e5e7eb';
    const barColor = isDark ? 'rgba(138, 180, 248, 0.85)' : 'rgba(37, 99, 235, 0.85)';
    const doughnutColors = isDark
        ? ['#8ab4f8', '#c58af9', '#81c995', '#fcad70', '#78d9ec', '#f28b82']
        : ['#2563eb', '#7c3aed', '#059669', '#ea580c', '#0891b2', '#dc2626'];

    Chart.defaults.color = textColor;
    Chart.defaults.font.family = "'Inter', sans-serif";

    // 1. Skills Bar Chart
    const ctxSkills = document.getElementById('skills-chart');
    if (ctxSkills) {
        if (skillsChartInstance) skillsChartInstance.destroy();
        skillsChartInstance = new Chart(ctxSkills, {
            type: 'bar',
            data: {
                labels: topSkills.map(s => s[0]),
                datasets: [{
                    label: 'Jobs with skill',
                    data: topSkills.map(s => s[1]),
                    backgroundColor: barColor,
                    borderRadius: 4,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { stepSize: 1 },
                        grid: { color: gridColor, drawBorder: false }
                    },
                    x: {
                        grid: { display: false }
                    }
                }
            }
        });
    }

    // 2. Location Doughnut Chart
    const ctxLoc = document.getElementById('location-chart');
    if (ctxLoc) {
        if (locationChartInstance) locationChartInstance.destroy();
        locationChartInstance = new Chart(ctxLoc, {
            type: 'doughnut',
            data: {
                labels: topLocations.map(l => l[0]),
                datasets: [{
                    data: topLocations.map(l => l[1]),
                    backgroundColor: doughnutColors,
                    borderWidth: isDark ? 0 : 2,
                    borderColor: isDark ? 'transparent' : '#ffffff',
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '70%',
                plugins: {
                    legend: { position: 'right' }
                }
            }
        });
    }
}

// ═══════════════════════════════════════════════════════════
// VIEW 2: QUERY → GRAPH (Parse)
// ═══════════════════════════════════════════════════════════

// ── Wizard state ────────────────────────────────────────────
let _wizardData = null;

async function wizardParse() {
    const query = document.getElementById('parse-input').value.trim();
    if (!query) {
        document.getElementById('parse-input').focus();
        return;
    }

    // Show loading, hide others
    hide('parse-empty');
    hide('wizard-step-2');
    hide('wizard-step-3');
    show('parse-loading');

    // Reset step indicators
    document.getElementById('sf-parse').className = 'step-item active';
    document.getElementById('sf-extract').className = 'step-item';
    document.getElementById('sf-cypher').className = 'step-item';

    try {
        const res = await fetch(`${API_BASE}/api/v1/query/parse`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query }),
        });
        const data = await res.json();
        _wizardData = data;

        // Render entities into step 2
        renderWizardEntities(data);

        // Update step flow: parse done, extract active
        document.getElementById('sf-parse').className = 'step-item done';
        document.getElementById('sf-extract').className = 'step-item active';

        // Show step 2
        show('wizard-step-2');
    } catch (err) {
        el('parse-entities').innerHTML = `<div class="msg-error">Parse failed: ${err.message}</div>`;
        show('wizard-step-2');
    } finally {
        hide('parse-loading');
    }
}

function renderWizardEntities(data) {
    const entities = data.entities || {};
    let html = '';

    if (entities.skills && entities.skills.length > 0) {
        html += `<div class="entity-group">
            <div class="entity-group-label">🎯 Skills Extracted (${entities.skills.length})</div>
            <div class="entity-list">
                ${entities.skills.map(s => `<span class="entity-tag skill-entity">${escapeHtml(s)}</span>`).join('')}
            </div>
        </div>`;
    }

    if (entities.locations && entities.locations.length > 0) {
        html += `<div class="entity-group">
            <div class="entity-group-label">📍 Locations Detected (${entities.locations.length})</div>
            <div class="entity-list">
                ${entities.locations.map(l => `<span class="entity-tag location-entity">${escapeHtml(l)}</span>`).join('')}
            </div>
        </div>`;
    }

    if (!html) {
        html = `<p class="text-muted text-sm">No entities extracted from this query. Try using known skill names like "Python", "React", "Docker".</p>`;
    }

    el('parse-entities').innerHTML = html;
}

function wizardShowCypher() {
    if (!_wizardData) return;

    // Update step flow: extract done, cypher active
    document.getElementById('sf-extract').className = 'step-item done';
    document.getElementById('sf-cypher').className = 'step-item active';

    // Render Cypher
    el('parse-cypher').textContent = _wizardData.cypher?.cypher || 'No Cypher query generated';
    el('parse-explanation').textContent = _wizardData.cypher?.explanation || '';

    // Show step 3
    show('wizard-step-3');

    // Mark cypher as done after a moment
    setTimeout(() => {
        document.getElementById('sf-cypher').className = 'step-item done';
    }, 600);
}

function wizardReset() {
    // Hide steps 2 and 3
    hide('wizard-step-2');
    hide('wizard-step-3');

    // Reset step flow
    document.getElementById('sf-parse').className = 'step-item active';
    document.getElementById('sf-extract').className = 'step-item';
    document.getElementById('sf-cypher').className = 'step-item';

    // Clear input and show empty state
    document.getElementById('parse-input').value = '';
    show('parse-empty');
    _wizardData = null;
}

// ── Step 2 Wizard state ─────────────────────────────────────
let _s2SearchData = null;
let _s2ExpandData = null;

async function s2WizardSearch() {
    const query = document.getElementById('search-input').value.trim();
    if (!query) {
        document.getElementById('search-input').focus();
        return;
    }

    const topK = parseInt(document.getElementById('top-k').value);
    const searchBtn = document.getElementById('search-btn');

    // Show loading, hide others
    hide('search-empty');
    hide('s2-wizard-step-2');
    hide('s2-wizard-step-3');
    hide('s2-wizard-step-4');
    show('loading-section');
    searchBtn.disabled = true;
    searchBtn.textContent = 'Searching...';

    // Reset step indicators
    document.getElementById('s2f-search').className = 'step-item active';
    document.getElementById('s2f-expand').className = 'step-item';
    document.getElementById('s2f-retrieve').className = 'step-item';
    document.getElementById('s2f-score').className = 'step-item';

    try {
        // Call both APIs in parallel
        const [searchRes, expandRes] = await Promise.all([
            fetch(`${API_BASE}/api/v1/search`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, top_k: topK }),
            }),
            fetch(`${API_BASE}/api/v1/query/expand`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query }),
            }),
        ]);
        _s2SearchData = await searchRes.json();
        _s2ExpandData = await expandRes.json();

        // Render expansion into step 2
        s2RenderExpansion(_s2ExpandData);

        // Update step flow: search done, expand active
        document.getElementById('s2f-search').className = 'step-item done';
        document.getElementById('s2f-expand').className = 'step-item active';

        // Show step 2
        show('s2-wizard-step-2');
    } catch (err) {
        el('expansion-skills').innerHTML = `<div class="msg-error">Search failed: ${err.message}</div>`;
        show('s2-wizard-step-2');
    } finally {
        hide('loading-section');
        searchBtn.disabled = false;
        searchBtn.textContent = 'Search →';
    }
}

function s2RenderExpansion(data) {
    const skills = data.expanded_skills || [];
    el('expansion-count').textContent = `${skills.length} skills`;

    el('expansion-skills').innerHTML = skills.map(s => {
        const sourceClass = s.source || 'direct';
        const scoreStr = s.score === 1.0 ? '1.0' : s.score.toFixed(2);
        return `<span class="skill-tag ${sourceClass}" title="Score: ${scoreStr} | Source: ${s.source}">
            ${s.skill} <span style="opacity: 0.6; margin-left: 4px; font-family: var(--font-mono); font-size: 10px;">${scoreStr}</span>
        </span>`;
    }).join('');
}

function s2WizardShowResults() {
    if (!_s2SearchData) return;

    // Update step flow: expand done, retrieve active
    document.getElementById('s2f-expand').className = 'step-item done';
    document.getElementById('s2f-retrieve').className = 'step-item active';

    // Render results meta
    const data = _s2SearchData;
    el('results-meta').innerHTML = `
        <span>${data.total_results} result${data.total_results !== 1 ? 's' : ''} found</span>
        <span style="font-family: var(--font-mono); font-size: 12px;">${data.elapsed_ms.toFixed(0)}ms</span>
    `;

    if (data.results.length === 0) {
        el('results-grid').innerHTML = `
            <div class="empty-state">
                <div class="icon">📭</div>
                <p>No jobs matched your query. Try broader terms or different skills.</p>
            </div>
        `;
    } else {
        el('results-grid').innerHTML = data.results.map((job, i) => {
            const delay = i * 0.05;
            const scorePercent = Math.round(job.relevance_score * 100);

            return `
            <div class="result-card" style="animation-delay: ${delay}s;">
                <div class="result-header">
                    <span class="result-title">${escapeHtml(job.title)}</span>
                    <span class="result-score">
                        <span class="score-bar"><span class="score-fill" style="width: ${scorePercent}%"></span></span>
                        ${job.relevance_score.toFixed(2)}
                    </span>
                </div>
                <div class="result-description">${escapeHtml(job.description)}</div>
                <div class="result-location">📍 ${escapeHtml(job.location)}</div>
                <div class="result-skills">
                    ${job.skills.map(s => `<span class="skill-tag job-skill">${escapeHtml(s)}</span>`).join('')}
                </div>
                <div class="result-sources">
                    ${job.match_sources.map(s => `<span class="source-tag ${s}">${s}</span>`).join('')}
                </div>
            </div>
            `;
        }).join('');
    }

    // Show step 3
    show('s2-wizard-step-3');
}

function s2WizardShowScores() {
    if (!_s2SearchData) return;

    // Update step flow: retrieve done, score active
    document.getElementById('s2f-retrieve').className = 'step-item done';
    document.getElementById('s2f-score').className = 'step-item active';

    // Build score breakdown table
    const data = _s2SearchData;
    let tableHTML = `
        <div style="overflow-x: auto; margin-top: 12px;">
            <table style="width: 100%; border-collapse: collapse; font-size: 13px;">
                <thead>
                    <tr style="border-bottom: 2px solid var(--border-subtle); text-align: left;">
                        <th style="padding: 10px 8px; color: var(--text-secondary);">#</th>
                        <th style="padding: 10px 8px; color: var(--text-secondary);">Job Title</th>
                        <th style="padding: 10px 8px; color: var(--text-secondary); text-align: center;">Keyword<br><span style="font-size: 10px; opacity: 0.6;">×0.3</span></th>
                        <th style="padding: 10px 8px; color: var(--text-secondary); text-align: center;">Semantic<br><span style="font-size: 10px; opacity: 0.6;">×0.4</span></th>
                        <th style="padding: 10px 8px; color: var(--text-secondary); text-align: center;">Graph<br><span style="font-size: 10px; opacity: 0.6;">×0.3</span></th>
                        <th style="padding: 10px 8px; color: var(--text-secondary); text-align: center;">Final Score</th>
                    </tr>
                </thead>
                <tbody>
    `;

    data.results.forEach((job, i) => {
        tableHTML += `
            <tr style="border-bottom: 1px solid var(--border-subtle);">
                <td style="padding: 10px 8px; color: var(--text-muted);">${i + 1}</td>
                <td style="padding: 10px 8px; font-weight: 500;">${escapeHtml(job.title)}</td>
                <td style="padding: 10px 8px; text-align: center; color: var(--accent-orange); font-family: var(--font-mono);">${job.keyword_score.toFixed(2)}</td>
                <td style="padding: 10px 8px; text-align: center; color: var(--accent-purple); font-family: var(--font-mono);">${job.semantic_score.toFixed(2)}</td>
                <td style="padding: 10px 8px; text-align: center; color: var(--accent-cyan); font-family: var(--font-mono);">${job.graph_score.toFixed(2)}</td>
                <td style="padding: 10px 8px; text-align: center; font-weight: 700; color: var(--accent-green); font-family: var(--font-mono);">${job.relevance_score.toFixed(2)}</td>
            </tr>
        `;
    });

    tableHTML += `</tbody></table></div>`;
    el('score-breakdown-table').innerHTML = tableHTML;

    // Show step 4
    show('s2-wizard-step-4');

    // Mark score as done after a moment
    setTimeout(() => {
        document.getElementById('s2f-score').className = 'step-item done';
    }, 600);
}

function s2WizardReset() {
    // Hide steps 2, 3, 4
    hide('s2-wizard-step-2');
    hide('s2-wizard-step-3');
    hide('s2-wizard-step-4');

    // Reset step flow
    document.getElementById('s2f-search').className = 'step-item active';
    document.getElementById('s2f-expand').className = 'step-item';
    document.getElementById('s2f-retrieve').className = 'step-item';
    document.getElementById('s2f-score').className = 'step-item';

    // Clear input and show empty state
    document.getElementById('search-input').value = '';
    show('search-empty');
    _s2SearchData = null;
    _s2ExpandData = null;
}

// ═══════════════════════════════════════════════════════════
// VIEW 4: EVALUATION (Step 3 Wizard)
// ═══════════════════════════════════════════════════════════

function loadSampleEval() {
    const sample = [
        { query: "python machine learning", relevant_ids: [1, 6, 9, 18] },
        { query: "data engineering spark", relevant_ids: [2, 12, 19] },
        { query: "devops kubernetes docker", relevant_ids: [7, 11] },
    ];
    document.getElementById('eval-queries').value = JSON.stringify(sample, null, 2);
}

// ── Step 3 Wizard state ─────────────────────────────────────
let _s3EvalData = null;

async function s3WizardEvaluate() {
    const textarea = document.getElementById('eval-queries');
    const k = parseInt(document.getElementById('eval-k').value) || 5;

    let queries;
    try {
        queries = JSON.parse(textarea.value);
        if (!Array.isArray(queries) || queries.length === 0) throw new Error();
    } catch (e) {
        textarea.style.borderColor = 'var(--accent-red)';
        setTimeout(() => textarea.style.borderColor = '', 2000);
        return;
    }

    // Show loading, hide others
    hide('eval-empty');
    hide('s3-wizard-step-2');
    hide('s3-wizard-step-3');
    show('eval-loading');
    document.getElementById('eval-btn').disabled = true;

    // Reset step indicators
    document.getElementById('s3f-config').className = 'step-item active';
    document.getElementById('s3f-metrics').className = 'step-item';
    document.getElementById('s3f-detail').className = 'step-item';

    try {
        const res = await fetch(`${API_BASE}/api/v1/evaluate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ queries, k }),
        });
        _s3EvalData = await res.json();

        // Render aggregate metrics
        el('eval-metrics').innerHTML = `
            <div class="metric-card">
                <div class="metric-value">${(_s3EvalData.mean_precision * 100).toFixed(1)}%</div>
                <div class="metric-label">Mean Precision@${_s3EvalData.k}</div>
                <div class="metric-explain">% of top-${_s3EvalData.k} that are relevant</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">${(_s3EvalData.mean_recall * 100).toFixed(1)}%</div>
                <div class="metric-label">Mean Recall@${_s3EvalData.k}</div>
                <div class="metric-explain">% of relevant docs found in top-${_s3EvalData.k}</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">${(_s3EvalData.mean_ndcg * 100).toFixed(1)}%</div>
                <div class="metric-label">Mean nDCG@${_s3EvalData.k}</div>
                <div class="metric-explain">Ranking quality (100% = perfect)</div>
            </div>
        `;

        // Update step flow: config done, metrics active
        document.getElementById('s3f-config').className = 'step-item done';
        document.getElementById('s3f-metrics').className = 'step-item active';

        // Show step 2
        show('s3-wizard-step-2');
    } catch (err) {
        el('eval-metrics').innerHTML = `<div class="msg-error">Evaluation failed: ${err.message}</div>`;
        show('s3-wizard-step-2');
    } finally {
        hide('eval-loading');
        document.getElementById('eval-btn').disabled = false;
    }
}

function s3WizardShowDetail() {
    if (!_s3EvalData) return;

    // Update step flow: metrics done, detail active
    document.getElementById('s3f-metrics').className = 'step-item done';
    document.getElementById('s3f-detail').className = 'step-item active';

    // Build per-query table rows
    let rows = '';
    _s3EvalData.per_query.forEach(pq => {
        const pColor = pq.precision_at_k >= 0.5 ? 'var(--accent-green)' : 'var(--accent-orange)';
        const rColor = pq.recall_at_k >= 0.5 ? 'var(--accent-green)' : 'var(--accent-orange)';
        const nColor = pq.ndcg_at_k >= 0.5 ? 'var(--accent-green)' : 'var(--accent-orange)';
        rows += `
            <tr style="border-bottom: 1px solid var(--border-subtle);">
                <td style="padding: 10px 8px; font-weight: 500;">${escapeHtml(pq.query)}</td>
                <td style="padding: 10px 8px; text-align: center; color: ${pColor}; font-family: var(--font-mono);">${pq.precision_at_k.toFixed(3)}</td>
                <td style="padding: 10px 8px; text-align: center; color: ${rColor}; font-family: var(--font-mono);">${pq.recall_at_k.toFixed(3)}</td>
                <td style="padding: 10px 8px; text-align: center; color: ${nColor}; font-family: var(--font-mono);">${pq.ndcg_at_k.toFixed(3)}</td>
                <td style="padding: 10px 8px; text-align: center; font-weight: 600; font-family: var(--font-mono);">${pq.relevant_found}/${pq.retrieved_ids.length}</td>
            </tr>
        `;
    });
    el('eval-table-body').innerHTML = rows;

    // Show step 3
    show('s3-wizard-step-3');

    // Mark detail as done after a moment
    setTimeout(() => {
        document.getElementById('s3f-detail').className = 'step-item done';
    }, 600);
}

function s3WizardReset() {
    // Hide steps 2, 3
    hide('s3-wizard-step-2');
    hide('s3-wizard-step-3');

    // Reset step flow
    document.getElementById('s3f-config').className = 'step-item active';
    document.getElementById('s3f-metrics').className = 'step-item';
    document.getElementById('s3f-detail').className = 'step-item';

    // Clear data and show empty state
    document.getElementById('eval-queries').value = '';
    show('eval-empty');
    _s3EvalData = null;
}

// ═══════════════════════════════════════════════════════════
// VIEW 5: INGESTION
// ═══════════════════════════════════════════════════════════

function switchIngestTab(tab) {
    document.querySelectorAll('.ingest-tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.ingest-pane').forEach(p => p.classList.remove('active'));

    document.querySelector(`.ingest-tab[onclick*="${tab}"]`).classList.add('active');
    document.getElementById(`ingest-${tab}`).classList.add('active');
}

async function performIngest() {
    const title = document.getElementById('ingest-title').value.trim();
    const description = document.getElementById('ingest-desc').value.trim();
    const skillsRaw = document.getElementById('ingest-skills').value.trim();
    const location = document.getElementById('ingest-location').value.trim();

    if (!title || !description || !skillsRaw || !location) {
        el('ingest-result').innerHTML = '<div class="msg-error">All fields are required.</div>';
        return;
    }

    const skills = skillsRaw.split(',').map(s => s.trim()).filter(Boolean);

    try {
        const res = await fetch(`${API_BASE}/api/v1/ingest`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, description, skills, location }),
        });
        const data = await res.json();

        if (res.ok) {
            el('ingest-result').innerHTML = `
                <div class="msg-success">
                    ✅ Job ingested successfully! <strong>ID: ${data.id}</strong> — "${data.title}"
                    ${data.embeddings_updated ? ' · Embeddings updated' : ''}
                    ${data.graph_updated ? ' · Graph updated' : ''}
                </div>
            `;
            // Clear form
            document.getElementById('ingest-title').value = '';
            document.getElementById('ingest-desc').value = '';
            document.getElementById('ingest-skills').value = '';
            document.getElementById('ingest-location').value = '';
            loadStats();
            initThemeAndSidebar(); // Refresh stats
        } else {
            el('ingest-result').innerHTML = `<div class="msg-error">Error: ${JSON.stringify(data)}</div>`;
        }
    } catch (err) {
        el('ingest-result').innerHTML = `<div class="msg-error">Request failed: ${err.message}</div>`;
    }
}

async function performFetch() {
    const query = document.getElementById('fetch-query').value.trim();
    const count = parseInt(document.getElementById('fetch-count').value) || 5;

    if (!query) {
        el('fetch-result').innerHTML = '<div class="msg-error">Search query is required.</div>';
        return;
    }

    try {
        const res = await fetch(`${API_BASE}/api/v1/fetch`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query, count }),
        });
        const data = await res.json();

        if (res.ok) {
            el('fetch-result').innerHTML = `
                <div class="msg-success">
                    ✅ Fetched <strong>${data.fetched}</strong> jobs from <strong>${data.source}</strong> source.
                    Ingested <strong>${data.ingested}</strong> new jobs (IDs: ${data.ids.join(', ')}).
                </div>
            `;
            loadStats();
            initThemeAndSidebar(); // Refresh stats
        } else {
            el('fetch-result').innerHTML = `<div class="msg-error">Error: ${JSON.stringify(data)}</div>`;
        }
    } catch (err) {
        el('fetch-result').innerHTML = `<div class="msg-error">Request failed: ${err.message}</div>`;
    }
}

// ═══════════════════════════════════════════════════════════
// HELPERS
// ═══════════════════════════════════════════════════════════

function el(id) {
    return document.getElementById(id);
}

function show(id) {
    const element = document.getElementById(id);
    if (element) element.classList.remove('hidden');
}

function hide(id) {
    const element = document.getElementById(id);
    if (element) element.classList.add('hidden');
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}


// ═══════════════════════════════════════════════════════════
// THEME & SIDEBAR TOGGLE
// ═══════════════════════════════════════════════════════════

function initThemeAndSidebar() {
    const themeBtn = document.getElementById('theme-toggle');
    const themeIcon = document.getElementById('theme-icon');

    // Load saved theme
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    if (themeIcon) {
        themeIcon.textContent = savedTheme === 'dark' ? '☀️' : '🌙';
    }

    if (themeBtn) {
        themeBtn.addEventListener('click', () => {
            const currentTheme = document.documentElement.getAttribute('data-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';

            document.documentElement.setAttribute('data-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            if (themeIcon) {
                themeIcon.textContent = newTheme === 'dark' ? '☀️' : '🌙';
            }

            // Re-render charts with correct theme colors
            if (typeof loadStats === 'function') loadStats();
        });
    }

    const hamburgerBtn = document.getElementById('sidebar-toggle-btn');
    const sidebar = document.querySelector('.sidebar');
    const mainContent = document.querySelector('.main-content');

    if (hamburgerBtn && sidebar) {
        hamburgerBtn.addEventListener('click', () => {
            sidebar.classList.toggle('collapsed');
            if (mainContent) {
                mainContent.classList.toggle('expanded');
            }
            // Update label text
            const label = hamburgerBtn.querySelector('.toggle-label');
            if (label) {
                label.textContent = sidebar.classList.contains('collapsed') ? 'Expand' : 'Collapse';
            }
        });
    }
}
