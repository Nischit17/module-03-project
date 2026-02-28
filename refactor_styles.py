import re

css_path = "/Users/nischitds/Desktop/mod-03-project/static/styles.css"

with open(css_path, "r", encoding="utf-8") as f:
    css_content = f.read()

# 1. Replace the entire :root block
new_root = """:root {
    /* Background */
    --bg-primary: #f9fafb;
    --bg-secondary: #f3f4f6;
    --bg-card: #ffffff;
    --bg-glass: #ffffff;
    --bg-input: #ffffff;
    --bg-sidebar: #f9fafb;

    /* Text */
    --text-primary: #111827;
    --text-secondary: #4b5563;
    --text-muted: #9ca3af;
    --text-accent: #0f172a;

    /* Accents */
    --accent-blue: #2563eb;
    --accent-purple: #7c3aed;
    --accent-cyan: #0891b2;
    --accent-green: #059669;
    --accent-orange: #ea580c;
    --accent-red: #dc2626;
    --accent-gradient: #111827;
    --accent-gradient-2: #4b5563;

    /* Borders */
    --border-subtle: #e5e7eb;
    --border-hover: #d1d5db;

    /* Shadows */
    --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
    --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
    --shadow-glow: 0 0 0 2px rgba(37, 99, 235, 0.2);

    /* Radius */
    --radius-sm: 8px;
    --radius-md: 12px;
    --radius-lg: 16px;
    --radius-xl: 24px;
    --radius-full: 999px;

    /* Font */
    --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    --font-mono: 'JetBrains Mono', 'Fira Code', monospace;

    /* Transitions */
    --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
    --transition-fast: 150ms var(--ease-out);
    --transition-normal: 250ms var(--ease-out);
    --transition-slow: 400ms var(--ease-out);

    /* Sidebar */
    --sidebar-width: 272px;
}"""

css_content = re.sub(r':root\s*\{.*?\n\}', new_root, css_content, flags=re.DOTALL)

# 2. Disable body::before (which holds the background drift animation)
css_content = re.sub(r'body::before\s*\{[^}]+\}', 'body::before { display: none; }', css_content, flags=re.DOTALL)

# 3. Disable backdrop-filter everywhere (removing glassmorphism)
css_content = re.sub(r'backdrop-filter:\s*blur\([^)]+\);', '/* backdrop-filter removed */', css_content)

# 4. In specific places, transparency on hover cards or elements are hardcoded with rgba(...) overlapping colors.
# E.g., background: rgba(138, 180, 248, 0.08); 
# Let's replace hardcoded white transparent backgrounds (from var(--bg-glass) if any were hardcoded instead)
css_content = css_content.replace('rgba(255, 255, 255, 0.03)', 'var(--bg-secondary)')
css_content = css_content.replace('rgba(255, 255, 255, 0.05)', 'var(--bg-input)')
css_content = css_content.replace('rgba(255, 255, 255, 0.06)', 'var(--border-subtle)')
css_content = css_content.replace('rgba(255, 255, 255, 0.12)', 'var(--border-hover)')

# Let's also fix hardcoded neon colors to their solid equivalent or just rely on the accent variable (some are hardcoded like rgba(accent, 0.1)). This is actually fine in minimal light mode since transparent colored backgrounds look good as tagging elements.

# Ensure cypher block has white background and dark text, not dark transparent
css_content = css_content.replace('background: rgba(0, 0, 0, 0.3);', 'background: var(--bg-secondary); color: var(--text-primary);')

with open(css_path, "w", encoding="utf-8") as f:
    f.write(css_content)

print("CSS refactoring complete.")
