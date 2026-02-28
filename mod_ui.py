import re

html_path = "/Users/nischitds/Desktop/mod-03-project/static/index.html"
css_path = "/Users/nischitds/Desktop/mod-03-project/static/styles.css"
js_path = "/Users/nischitds/Desktop/mod-03-project/static/app.js"

# --- 1. CSS Modifications ---
with open(css_path, "r", encoding="utf-8") as f:
    css = f.read()

dark_theme = """
[data-theme="dark"] {
    --bg-primary: #0a0b0f;
    --bg-secondary: #12131a;
    --bg-card: rgba(18, 19, 26, 0.8);
    --bg-glass: rgba(255, 255, 255, 0.03);
    --bg-input: rgba(255, 255, 255, 0.05);
    --bg-sidebar: rgba(12, 13, 18, 0.95);

    --text-primary: #e8eaed;
    --text-secondary: #9aa0a6;
    --text-muted: #5f6368;
    --text-accent: #8ab4f8;

    --border-subtle: rgba(255, 255, 255, 0.06);
    --border-hover: rgba(255, 255, 255, 0.12);

    --accent-blue: #8ab4f8;
    --accent-purple: #c58af9;
    --accent-cyan: #78d9ec;
    --accent-green: #81c995;
    --accent-orange: #fcad70;
    --accent-red: #f28b82;
    --accent-gradient: linear-gradient(135deg, #8ab4f8, #c58af9);
    --accent-gradient-2: linear-gradient(135deg, #78d9ec, #81c995);
    
    --shadow-glow: 0 0 20px rgba(138, 180, 248, 0.15);
}

body {
    transition: background-color 0.3s var(--ease-out), color 0.3s var(--ease-out);
}
.card, .sidebar, .sidebar-header, .search-box, .form-input, .form-textarea, .result-card {
    transition: background-color 0.3s var(--ease-out), border-color 0.3s var(--ease-out), color 0.3s var(--ease-out), transform 0.25s var(--ease-out), box-shadow 0.25s var(--ease-out);
}
"""

if '[data-theme="dark"]' not in css:
    css = css.replace('/* ── Reset & Base ────────────────────────────────────────── */', dark_theme + '\n/* ── Reset & Base ────────────────────────────────────────── */')

# Add Sidebar collapse CSS
sidebar_css = """
/* Sidebar Toggle & Mobile */
.hamburger-btn {
    position: fixed;
    top: 24px;
    left: 24px;
    z-index: 1000;
    background: var(--bg-glass);
    border: 1px solid var(--border-subtle);
    color: var(--text-primary);
    border-radius: var(--radius-sm);
    width: 40px;
    height: 40px;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    box-shadow: var(--shadow-sm);
    transition: all var(--transition-fast);
}
.hamburger-btn:hover {
    background: var(--border-subtle);
}
.sidebar {
    transition: transform 0.3s var(--ease-out);
}
.sidebar.collapsed {
    transform: translateX(-100%);
}
.main-content {
    transition: margin-left 0.3s var(--ease-out), max-width 0.3s var(--ease-out);
}
.main-content.expanded {
    margin-left: 0;
    max-width: 100%;
}
@media (max-width: 900px) {
    .hamburger-btn { left: 16px; top: 16px; }
}

/* Tooltip for Architecture */
.arch-node {
    position: relative;
    cursor: help;
}
.arch-tooltip {
    position: absolute;
    bottom: 120%;
    left: 50%;
    transform: translateX(-50%) translateY(10px);
    width: 200px;
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-sm);
    padding: 12px;
    font-size: 11px;
    color: var(--text-secondary);
    box-shadow: var(--shadow-md);
    opacity: 0;
    visibility: hidden;
    transition: all var(--transition-fast);
    z-index: 10;
    text-align: left;
    pointer-events: none;
}
.arch-node:hover .arch-tooltip {
    opacity: 1;
    visibility: visible;
    transform: translateX(-50%) translateY(0);
}
.arch-tooltip strong {
    color: var(--text-primary);
    display: block;
    margin-bottom: 4px;
    font-size: 12px;
}
"""

if '.hamburger-btn' not in css:
    css += '\n' + sidebar_css

with open(css_path, "w", encoding="utf-8") as f:
    f.write(css)

# --- 2. HTML Modifications ---
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

# Add theme toggle & hamburger button
toggle_btn_html = """
                <button class="nav-item" id="theme-toggle" style="width: 100%; text-align: left; background: none; margin-top: auto; border: 1px solid var(--border-subtle);">
                    <span class="nav-icon" id="theme-icon">🌙</span>
                    Toggle Theme
                </button>
"""
if 'id="theme-toggle"' not in html:
    html = html.replace('</aside>', f'{toggle_btn_html}        </aside>')

hamburger_html = """
        <button class="hamburger-btn" id="hamburger-btn" aria-label="Toggle Sidebar">
            <svg viewBox="0 0 24 24" width="20" height="20" stroke="currentColor" stroke-width="2" fill="none"><line x1="3" y1="12" x2="21" y2="12"></line><line x1="3" y1="6" x2="21" y2="6"></line><line x1="3" y1="18" x2="21" y2="18"></line></svg>
        </button>
"""
if 'id="hamburger-btn"' not in html:
    html = html.replace('<div class="app-layout">', f'<div class="app-layout">\n{hamburger_html}')

# Add tooltips to arch nodes
tooltips = {
    "User Query": "<strong>What is it?</strong> Natural language text input.<br><strong>Why?</strong> Users search naturally without knowing database schemas.<br><strong>Solves:</strong> Lowers the barrier to entry for job searching.",
    "Entity Extractor": "<strong>What is it?</strong> NLP module (spaCy/regex).<br><strong>Why?</strong> Isolates skills & locations from unstructured text.<br><strong>Solves:</strong> Bridges unstructured intent to structured data.",
    "Knowledge Graph": "<strong>What is it?</strong> Neo4j graph database.<br><strong>Why?</strong> Maps hierarchical relationships between skills.<br><strong>Solves:</strong> Detects required vs optional skills logically.",
    "SBERT Expansion": "<strong>What is it?</strong> Sentence-BERT embedding model.<br><strong>Why?</strong> Finds semantic proximity between terms (e.g. ML = Machine Learning).<br><strong>Solves:</strong> Mitigates exact-keyword mismatch.",
    "Hybrid Engine": "<strong>What is it?</strong> Multi-channel retrieval.<br><strong>Why?</strong> Combines TF-IDF, Vector Search, and Graph matching.<br><strong>Solves:</strong> Yields the most relevant unified search results.",
    "Ranked Results": "<strong>What is it?</strong> Final sorted list.<br><strong>Why?</strong> Surfaces highest relevance jobs first.<br><strong>Solves:</strong> Reduces cognitive load for the user."
}

for node_name, tooltip_content in tooltips.items():
    if f'<div class="arch-tooltip">{tooltip_content}</div>' not in html:
        # We need to insert it inside the node
        # <span class="arch-label">User Query</span>
        import re
        html = re.sub(
            fr'(<div class="arch-node">.*?<span class="arch-label">{node_name}</span>.*?<span class="arch-tech">.*?</span>)',
            fr'\1\n                                <div class="arch-tooltip">{tooltip_content}</div>',
            html,
            flags=re.DOTALL
        )

# Update Project Overview goals
new_goals = """
                        <ul>
                            <li><strong>Convert keyword query &rarr; graph query</strong></li>
                            <li><strong>Retrieve semantically related results</strong></li>
                            <li><strong>Evaluate relevance score</strong></li>
                        </ul>
"""
if "Convert keyword query" not in html:
    html = html.replace(
        '<p>\n                            A production-grade system that converts natural-language job-search queries into\n                            knowledge-graph queries, expands them using Sentence-BERT embeddings, and retrieves\n                            results via a hybrid retrieval engine. Built as an M.Tech Data Engineering project.\n                        </p>',
        f'<p>\n                            A production-grade system built as an M.Tech Data Engineering project. It focuses on three core objectives:\n                        </p>\n{new_goals}'
    )

# Force 2x2 grid in CSS (in styles directly or via inline class update)
# feature-cards-grid already uses grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
# We will change it to strict 1fr 1fr for desktop
css = css.replace("grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));", "grid-template-columns: 1fr 1fr;")
with open(css_path, "w", encoding="utf-8") as f:
    f.write(css)

# Update Technology Stack cards
tech_stack_html = """
                    <div class="feature-cards-grid">
                        <div class="feature-card">
                            <div class="fc-icon">⚡</div>
                            <div class="fc-title">FastAPI (Python)</div>
                            <div class="fc-desc"><strong>What:</strong> Asynchronous Python web framework.<br><strong>Why:</strong> Powers our high-performance HTTP endpoints for searching and processing in real-time.</div>
                        </div>
                        <div class="feature-card">
                            <div class="fc-icon">🕸️</div>
                            <div class="fc-title">Neo4j (Cypher)</div>
                            <div class="fc-desc"><strong>What:</strong> Graph Database.<br><strong>Why:</strong> Efficiently models relationships between technical skills and job requirements.</div>
                        </div>
                        <div class="feature-card">
                            <div class="fc-icon">🧠</div>
                            <div class="fc-title">Sentence-BERT</div>
                            <div class="fc-desc"><strong>What:</strong> all-MiniLM-L6-v2 Model.<br><strong>Why:</strong> Generates dense vector embeddings to calculate semantic similarity between queries.</div>
                        </div>
                        <div class="feature-card">
                            <div class="fc-icon">🧪</div>
                            <div class="fc-title">Pytest & HTTPX</div>
                            <div class="fc-desc"><strong>What:</strong> Testing suite.<br><strong>Why:</strong> Validates pipeline correctness via 148 automated behavioral tests.</div>
                        </div>
                    </div>
"""
if "⚡" not in html and "FastAPI (Python)" not in html:
    # replace the existing table logic
    table_regex = re.compile(r'<div class="card">\s*<table.*?</table>\s*</div>', re.DOTALL)
    html = table_regex.sub(tech_stack_html, html)

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)

# --- 3. JS Modifications ---
with open(js_path, "r", encoding="utf-8") as f:
    js = f.read()

theme_sidebar_js = """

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
        });
    }

    const hamburgerBtn = document.getElementById('hamburger-btn');
    const sidebar = document.querySelector('.sidebar');
    const mainContent = document.querySelector('.main-content');

    if (hamburgerBtn && sidebar) {
        hamburgerBtn.addEventListener('click', () => {
            sidebar.classList.toggle('collapsed');
            if (mainContent) {
                mainContent.classList.toggle('expanded');
            }
        });
    }
}
"""

if 'initThemeAndSidebar' not in js:
    js += theme_sidebar_js
    js = js.replace("loadStats();", "loadStats();\n    initThemeAndSidebar();")

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js)

print("Modifications complete.")
