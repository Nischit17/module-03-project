import re

html_path = "/Users/nischitds/Desktop/mod-03-project/static/index.html"
css_path = "/Users/nischitds/Desktop/mod-03-project/static/styles.css"

# --- 1. CSS Modifications ---
with open(css_path, "r", encoding="utf-8") as f:
    css = f.read()

# Fix .sidebar transition and .sidebar.collapsed
css = css.replace(
""".sidebar {
    transition: transform 0.3s var(--ease-out);
}

.sidebar.collapsed {
    transform: translateX(-100%);
}""",
""".sidebar {
    transition: width 0.3s var(--ease-out);
    overflow-x: hidden;
}

.sidebar.collapsed {
    width: 68px;
    transform: none;
}
.sidebar.collapsed .sidebar-title,
.sidebar.collapsed .sidebar-subtitle,
.sidebar.collapsed .sidebar-status,
.sidebar.collapsed .nav-section-label,
.sidebar.collapsed .sidebar-footer {
    display: none;
    opacity: 0;
}
.sidebar.collapsed .sidebar-header {
    padding: 20px 14px 16px;
}
.sidebar.collapsed .nav-item {
    justify-content: center;
    padding: 10px 0;
}
.sidebar.collapsed .nav-item {
    color: transparent;
}
.sidebar.collapsed .nav-item .nav-icon,
.sidebar.collapsed .nav-item .nav-step {
    color: var(--text-secondary);
}
.sidebar.collapsed .nav-item.active .nav-icon,
.sidebar.collapsed .nav-item.active .nav-step {
    color: var(--accent-blue);
}
.sidebar.collapsed #theme-toggle {
    color: transparent;
}
.sidebar.collapsed #theme-toggle .nav-icon {
    color: var(--text-primary);
}
.nav-item {
    white-space: nowrap;
}"""
)

# Fix .main-content.expanded
css = css.replace(
""".main-content.expanded {
    margin-left: 0;
    max-width: 100%;
}""",
""".main-content.expanded {
    margin-left: 68px;
    max-width: calc(100% - 68px);
}"""
)

# Fix feature-cards-grid 3 columns
css = css.replace("grid-template-columns: 1fr 1fr;", "grid-template-columns: repeat(3, 1fr);")

# Fix architecture diagram overflow
css = css.replace(
""".architecture-diagram {
    padding: 24px;
    background: var(--bg-glass);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-lg);
    margin-bottom: 20px;
    overflow-x: auto;
}""",
""".architecture-diagram {
    padding: 24px;
    background: var(--bg-glass);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-lg);
    margin-bottom: 20px;
    overflow: visible; /* fixed tooltip clipping */
}"""
)

# Add custom layout for overview text
if ".overview-lead" not in css:
    css += """
.overview-lead {
    font-size: 15px;
    color: var(--text-primary);
    margin-bottom: 12px;
}
.overview-list {
    margin-top: 12px;
    margin-bottom: 24px;
    padding-left: 20px;
    color: var(--text-secondary);
    font-size: 14px;
}
.overview-list li {
    margin-bottom: 8px;
}
"""

with open(css_path, "w", encoding="utf-8") as f:
    f.write(css)

# --- 2. HTML Modifications ---
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

old_overview = """                        <p>
                            A production-grade system built as an M.Tech Data Engineering project. It focuses on three
                            core objectives:
                        </p>

                        <ul>
                            <li><strong>Convert keyword query &rarr; graph query</strong></li>
                            <li><strong>Retrieve semantically related results</strong></li>
                            <li><strong>Evaluate relevance score</strong></li>
                        </ul>"""

new_overview = """                        <p class="overview-lead">
                            <strong>Semantic Query Expansion</strong> is a production-grade information retrieval system designed to bridge the gap between human intuition and strict database schemas. Built as part of an M.Tech Data Engineering project, it empowers natural language job searches by leveraging an advanced AI pipeline.
                        </p>
                        <p style="font-size: 14px; color: var(--text-secondary); margin-bottom: 16px;">
                            Instead of relying purely on exact keyword matches, this system interprets the <em>meaning</em> behind a search. It actively parses unstructured text to identify entities (like tools or skills), maps them against a highly interconnected <strong>Neo4j Knowledge Graph</strong>, and expands the search perimeter using dense vector embeddings powered by a <strong>Sentence-BERT (all-MiniLM-L6-v2)</strong> machine learning model.
                        </p>
                        <p style="font-size: 14px; color: var(--text-secondary);">
                            The architecture operates on three core technical objectives to guarantee high relevance:
                        </p>
                        <ul class="overview-list">
                            <li><strong>1. Convert Keyword Query → Graph Query:</strong> Employs proprietary NLP parsers to dissect raw search strings, extracting exact skills and geographic locations, which are then autonomously translated into structured Cypher queries.</li>
                            <li><strong>2. Retrieve Semantically Related Results:</strong> Expands upon the core intent. A search for "Machine Learning" natively pulls jobs requiring "Deep Learning" or "TensorFlow" by combining graph traversal with embedding similarity in a multi-channel hybrid engine.</li>
                            <li><strong>3. Evaluate Relevance Score:</strong> Quantifies the engine's success natively. Every search result is graded against rigorous Information Retrieval metrics like <em>Precision@K</em>, <em>Recall@K</em>, and <em>nDCG@K</em> using predefined ground-truth labels.</li>
                        </ul>"""

if "A production-grade system built as an M.Tech" in html:
    html = html.replace(old_overview, new_overview)

# Cache bust css
html = re.sub(r'href="/static/styles\.css\?v=\d+"', 'href="/static/styles.css?v=4"', html)

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)

print("Modifications complete.")
