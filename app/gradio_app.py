"""
Code Surgery Bot — Production Gradio UI
Stunning dark glassmorphism interface for the AMD Hackathon demo
"""

import os
import sys
import logging
import time
from typing import Generator, Tuple

import gradio as gr

# Add project root to path so imports work when launched from any dir
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from src.agents.pr_analyzer import PRAnalyzerAgent
from src.agents.coordinator import CoordinatorAgent
from src.agents.report_generator import ReportGeneratorAgent
from src.models.llm_client import LLMClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)

# ─── Agent Singleton ─────────────────────────────────────────────────────────
_agents_ready = False
_pr_analyzer: PRAnalyzerAgent = None
_coordinator: CoordinatorAgent = None
_report_generator: ReportGeneratorAgent = None


def _init_agents():
    global _agents_ready, _pr_analyzer, _coordinator, _report_generator
    if _agents_ready:
        return True
    try:
        llm_client = LLMClient()
        _pr_analyzer = PRAnalyzerAgent()
        _coordinator = CoordinatorAgent(llm_client)
        _report_generator = ReportGeneratorAgent(llm_client)
        _agents_ready = True
        logger.info("✅ All agents initialized successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Agent init failed: {e}")
        return False


# ─── Core Review Function ─────────────────────────────────────────────────────
def review_pr_stream(pr_url: str, depth: str) -> Generator:
    """Streaming PR review — yields progress updates then final report"""

    # Validation
    if not pr_url or not pr_url.strip():
        yield "❌ Please enter a GitHub PR URL", "", "", "", gr.update(visible=False)
        return

    pr_url = pr_url.strip()
    if "github.com" not in pr_url or "/pull/" not in pr_url:
        yield (
            "❌ Invalid URL",
            "Please enter a valid GitHub PR URL like: https://github.com/owner/repo/pull/123",
            "", "", gr.update(visible=False)
        )
        return

    # Init agents
    yield "🚀 Initializing AI agents...", "", "", "", gr.update(visible=False)
    if not _init_agents():
        yield (
            "❌ Initialization Failed",
            "Could not initialize agents. Check your GEMINI_API_KEY and GITHUB_TOKEN in .env",
            "", "", gr.update(visible=False)
        )
        return

    try:
        start_time = time.time()

        # Step 1: Fetch PR
        yield (
            "🔍 Step 1/4 — Fetching PR from GitHub...",
            "", "", "", gr.update(visible=False)
        )
        pr_data = _pr_analyzer.analyze(pr_url)
        files_count = len(pr_data.get("processed_files", []))
        pr_title = pr_data.get("title", "Unknown PR")
        pr_author = pr_data.get("author", "Unknown")
        additions = pr_data.get("total_additions", 0)
        deletions = pr_data.get("total_deletions", 0)

        yield (
            f"✅ PR fetched: \"{pr_title}\" ({files_count} files, +{additions}/-{deletions})",
            "", "", "", gr.update(visible=False)
        )

        # Step 2: Run agents
        agent_emoji = {"quick": "⚡", "standard": "🤖", "deep": "🔬"}.get(depth, "🤖")
        yield (
            f"{agent_emoji} Step 2/4 — Dispatching 4 specialized AI agents in parallel...",
            "", "", "", gr.update(visible=False)
        )
        consolidated = _coordinator.coordinate(pr_data, parallel=True)
        findings_count = len(consolidated.get("findings", []))

        yield (
            f"✅ Agents done: {findings_count} issues found across {files_count} files",
            "", "", "", gr.update(visible=False)
        )

        # Step 3: Generate report
        yield (
            "📝 Step 3/4 — Report Generator synthesizing findings...",
            "", "", "", gr.update(visible=False)
        )
        report_md = _report_generator.generate(consolidated)
        findings = consolidated.get("findings", [])
        score = _report_generator._calculate_score(findings)
        verdict = _report_generator._determine_verdict(score)

        elapsed = round(time.time() - start_time, 1)

        # Step 4: Format output
        yield (
            "⚡ Step 4/4 — Formatting and rendering results...",
            "", "", "", gr.update(visible=False)
        )

        # Verdict badge
        verdict_display = {
            "approve": "✅ APPROVED",
            "request_changes": "⚠️ REQUEST CHANGES",
            "reject": "❌ REJECTED",
        }.get(verdict, "⚠️ REVIEW NEEDED")

        # Score color
        score_color = "🟢" if score >= 80 else "🟡" if score >= 50 else "🔴"

        # Severity breakdown
        critical = sum(1 for f in findings if str(f.get("severity", "")).lower() == "critical")
        high = sum(1 for f in findings if str(f.get("severity", "")).lower() == "high")
        medium = sum(1 for f in findings if str(f.get("severity", "")).lower() == "medium")
        low = sum(1 for f in findings if str(f.get("severity", "")).lower() in ("low", "style"))

        metrics_md = f"""### 📊 Review Metrics
| Metric | Value |
|--------|-------|
| **PR Title** | {pr_title} |
| **Author** | @{pr_author} |
| **Files Reviewed** | {files_count} |
| **Changes** | +{additions} / -{deletions} |
| **Issues Found** | {findings_count} total |
| **Score** | {score_color} **{score}/100** |
| **Verdict** | {verdict_display} |
| **Review Time** | {elapsed}s |

#### Severity Breakdown
🔴 Critical: `{critical}` &nbsp;&nbsp; 🟠 High: `{high}` &nbsp;&nbsp; 🟡 Medium: `{medium}` &nbsp;&nbsp; 🟢 Low: `{low}`"""

        status_final = f"✅ Review Complete in {elapsed}s — Score: {score}/100 — {verdict_display}"

        yield (
            status_final,
            metrics_md,
            report_md,
            pr_title,
            gr.update(visible=True),
        )

    except Exception as e:
        logger.error(f"Review failed: {e}", exc_info=True)
        error_type = type(e).__name__
        yield (
            f"❌ Review Failed: {error_type}",
            f"**Error:** {str(e)}\n\nCheck that:\n- Your GITHUB_TOKEN has access to this repo\n- The PR URL is correct\n- Your GEMINI_API_KEY is valid",
            "",
            "",
            gr.update(visible=False),
        )


# ─── CSS Theme ────────────────────────────────────────────────────────────────
CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Global ── */
*, *::before, *::after { box-sizing: border-box; }

body, .gradio-container {
    font-family: 'Inter', sans-serif !important;
    background: #060914 !important;
    color: #e2e8f0 !important;
}

.gradio-container {
    max-width: 1100px !important;
    margin: 0 auto !important;
    padding: 0 16px !important;
}

/* ── Hero Banner ── */
.hero-banner {
    text-align: center;
    padding: 48px 24px 32px;
    background: linear-gradient(135deg, rgba(99,102,241,0.12), rgba(168,85,247,0.08));
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 20px;
    margin-bottom: 24px;
    position: relative;
    overflow: hidden;
}

.hero-banner::before {
    content: '';
    position: absolute;
    top: -50%; left: -50%;
    width: 200%; height: 200%;
    background: radial-gradient(ellipse at center, rgba(99,102,241,0.06) 0%, transparent 60%);
    animation: pulse-bg 4s ease-in-out infinite;
}

@keyframes pulse-bg {
    0%, 100% { opacity: 0.5; }
    50% { opacity: 1; }
}

.hero-title {
    font-size: 3rem;
    font-weight: 800;
    background: linear-gradient(135deg, #818cf8, #c084fc, #f472b6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0 0 8px;
    letter-spacing: -1px;
    position: relative;
}

.hero-subtitle {
    font-size: 1.1rem;
    color: #94a3b8;
    margin: 0 0 20px;
    position: relative;
}

.badge-row {
    display: flex;
    justify-content: center;
    gap: 10px;
    flex-wrap: wrap;
    position: relative;
}

.badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 14px;
    border-radius: 100px;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid;
    backdrop-filter: blur(8px);
}

.badge-amd { background: rgba(237,73,40,0.15); border-color: rgba(237,73,40,0.4); color: #fb923c; }
.badge-crew { background: rgba(99,102,241,0.15); border-color: rgba(99,102,241,0.4); color: #818cf8; }
.badge-gemini { background: rgba(16,185,129,0.15); border-color: rgba(16,185,129,0.4); color: #34d399; }
.badge-agents { background: rgba(168,85,247,0.15); border-color: rgba(168,85,247,0.4); color: #c084fc; }

/* ── Cards ── */
.glass-card {
    background: rgba(255,255,255,0.03) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 16px !important;
    backdrop-filter: blur(12px) !important;
    padding: 20px !important;
}

/* ── Input Overrides ── */
input[type="text"], textarea, select, .gr-textbox textarea {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.95rem !important;
    transition: border-color 0.2s !important;
}

input[type="text"]:focus, textarea:focus {
    border-color: rgba(99,102,241,0.5) !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,0.12) !important;
    outline: none !important;
}

/* ── Primary Button ── */
.btn-primary, button.primary, button[variant="primary"] {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    border: none !important;
    border-radius: 12px !important;
    color: white !important;
    font-weight: 700 !important;
    font-size: 1.05rem !important;
    letter-spacing: 0.3px !important;
    padding: 14px 32px !important;
    cursor: pointer !important;
    transition: all 0.25s !important;
    box-shadow: 0 4px 24px rgba(99,102,241,0.35) !important;
}

.btn-primary:hover, button.primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 32px rgba(99,102,241,0.5) !important;
}

/* ── Markdown output ── */
.markdown-body, .prose {
    font-family: 'Inter', sans-serif !important;
    color: #e2e8f0 !important;
    line-height: 1.7 !important;
}

.markdown-body h1, .markdown-body h2, .markdown-body h3 {
    color: #f1f5f9 !important;
}

.markdown-body code {
    font-family: 'JetBrains Mono', monospace !important;
    background: rgba(99,102,241,0.12) !important;
    border: 1px solid rgba(99,102,241,0.2) !important;
    border-radius: 6px !important;
    padding: 2px 6px !important;
    color: #a5b4fc !important;
    font-size: 0.85em !important;
}

.markdown-body pre {
    background: rgba(0,0,0,0.4) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 12px !important;
    padding: 16px !important;
}

.markdown-body table {
    width: 100% !important;
    border-collapse: collapse !important;
}

.markdown-body th {
    background: rgba(99,102,241,0.15) !important;
    color: #a5b4fc !important;
    padding: 10px 14px !important;
    font-weight: 600 !important;
    text-align: left !important;
}

.markdown-body td {
    padding: 10px 14px !important;
    border-bottom: 1px solid rgba(255,255,255,0.06) !important;
    color: #cbd5e1 !important;
}

/* ── Status box ── */
.status-box textarea {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.9rem !important;
    color: #a5b4fc !important;
}

/* ── Agent pills row ── */
.agents-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin: 16px 0;
}

.agent-pill {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 14px;
    border-radius: 12px;
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.07);
    transition: all 0.2s;
}

.agent-pill:hover {
    background: rgba(99,102,241,0.08);
    border-color: rgba(99,102,241,0.3);
    transform: translateY(-2px);
}

/* ── Accordion ── */
.gr-accordion {
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 14px !important;
    background: rgba(255,255,255,0.02) !important;
}

/* ── Labels ── */
label, .gr-form > label, .block > label {
    color: #94a3b8 !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.8px !important;
    margin-bottom: 6px !important;
}

/* ── Footer ── */
.footer-strip {
    text-align: center;
    padding: 24px;
    color: #475569;
    font-size: 0.82rem;
    border-top: 1px solid rgba(255,255,255,0.06);
    margin-top: 32px;
}

footer { display: none !important; }

/* ── Animations ── */
@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(20px); }
    to { opacity: 1; transform: translateY(0); }
}

.gradio-container > * { animation: fadeInUp 0.4s ease forwards; }
"""


# ─── Build Demo ───────────────────────────────────────────────────────────────
def create_demo() -> gr.Blocks:
    with gr.Blocks(title="🔬 Code Surgery Bot") as demo:

        # ── Hero ──
        gr.HTML("""
        <div class="hero-banner">
            <div class="hero-title">🔬 Code Surgery Bot</div>
            <div class="hero-subtitle">Autonomous Multi-Agent AI for GitHub PR Code Reviews</div>
            <div class="badge-row">
                <span class="badge badge-amd">🔴 AMD MI300X + ROCm</span>
                <span class="badge badge-crew">🤖 CrewAI Agents</span>
                <span class="badge badge-gemini">✨ Gemini Flash</span>
                <span class="badge badge-agents">🧬 4 Specialized Agents</span>
            </div>
        </div>
        """)

        # ── Input Row ──
        with gr.Row(equal_height=True):
            with gr.Column(scale=4):
                pr_url = gr.Textbox(
                    label="🔗 GitHub Pull Request URL",
                    placeholder="https://github.com/owner/repo/pull/123",
                    lines=1,
                    elem_classes=["glass-card"],
                )
            with gr.Column(scale=1, min_width=160):
                depth = gr.Dropdown(
                    choices=["quick", "standard", "deep"],
                    value="standard",
                    label="🎯 Review Depth",
                    interactive=True,
                )

        review_btn = gr.Button(
            "⚡ Run Code Surgery →",
            variant="primary",
            size="lg",
        )

        # ── Status ──
        status_out = gr.Textbox(
            label="⚙️ Agent Status",
            interactive=False,
            lines=1,
            elem_classes=["status-box"],
        )

        # ── Metrics ──
        metrics_out = gr.Markdown(
            value="",
            visible=True,
            elem_classes=["glass-card"],
        )

        # ── Report ──
        with gr.Accordion("📋 Full Review Report", open=True):
            report_out = gr.Markdown(
                value="> Paste a PR URL above and click **Run Code Surgery** to get started.",
                elem_classes=["glass-card"],
            )

        # ── Copy button (hidden until review done) ──
        pr_title_state = gr.State("")
        copy_btn = gr.Button("📋 Copy Report to Clipboard", visible=False, variant="secondary")

        # ── Agent breakdown ──
        gr.HTML("""
        <div style="margin-top:32px; margin-bottom:8px;">
            <h3 style="color:#94a3b8;font-size:0.82rem;font-weight:700;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px;">
                🤖 AGENT PIPELINE
            </h3>
            <div class="agents-grid">
                <div class="agent-pill">
                    <span style="font-size:1.4rem">📋</span>
                    <div>
                        <div style="font-weight:700;color:#f1f5f9;font-size:0.9rem">PR Analyzer</div>
                        <div style="color:#64748b;font-size:0.78rem;margin-top:2px">Fetches diffs, metadata, AST</div>
                    </div>
                </div>
                <div class="agent-pill">
                    <span style="font-size:1.4rem">🔍</span>
                    <div>
                        <div style="font-weight:700;color:#f1f5f9;font-size:0.9rem">Logic Checker</div>
                        <div style="color:#64748b;font-size:0.78rem;margin-top:2px">Null ptrs, race conditions, bugs</div>
                    </div>
                </div>
                <div class="agent-pill">
                    <span style="font-size:1.4rem">🔒</span>
                    <div>
                        <div style="font-weight:700;color:#f1f5f9;font-size:0.9rem">Security Agent</div>
                        <div style="color:#64748b;font-size:0.78rem;margin-top:2px">OWASP Top 10, CVEs, secrets</div>
                    </div>
                </div>
                <div class="agent-pill">
                    <span style="font-size:1.4rem">✨</span>
                    <div>
                        <div style="font-weight:700;color:#f1f5f9;font-size:0.9rem">Style Agent</div>
                        <div style="color:#64748b;font-size:0.78rem;margin-top:2px">DRY, naming, complexity</div>
                    </div>
                </div>
                <div class="agent-pill">
                    <span style="font-size:1.4rem">📝</span>
                    <div>
                        <div style="font-weight:700;color:#f1f5f9;font-size:0.9rem">Doc Agent</div>
                        <div style="color:#64748b;font-size:0.78rem;margin-top:2px">Docstrings, TODOs, clarity</div>
                    </div>
                </div>
                <div class="agent-pill">
                    <span style="font-size:1.4rem">📊</span>
                    <div>
                        <div style="font-weight:700;color:#f1f5f9;font-size:0.9rem">Report Generator</div>
                        <div style="color:#64748b;font-size:0.78rem;margin-top:2px">Score, verdict, code fixes</div>
                    </div>
                </div>
            </div>
        </div>
        """)

        # ── Example PRs ──
        with gr.Accordion("📚 Example PRs to Try", open=False):
            gr.Markdown("""
> **Note:** These are example public PRs — results depend on whether the PR URL is still accessible.
> For best results, use a PR from a public repository that you have read access to.
            """)
            gr.Examples(
                examples=[
                    ["https://github.com/gradio-app/gradio/pull/9000", "standard"],
                    ["https://github.com/fastapi/fastapi/pull/10000", "quick"],
                    ["https://github.com/tiangolo/fastapi/pull/100", "deep"],
                ],
                inputs=[pr_url, depth],
                label="Click any example to load it",
            )

        # ── Footer ──
        gr.HTML("""
        <div class="footer-strip">
            🔬 <strong>Code Surgery Bot</strong> — Built for AMD Developer Hackathon 2025 &nbsp;|&nbsp;
            Powered by AMD MI300X + ROCm + CrewAI + Gemini Flash &nbsp;|&nbsp;
            <a href="https://github.com/MITHILESHK11/code-surgery-bot" target="_blank" style="color:#818cf8">⭐ Star on GitHub</a>
        </div>
        """)

        # ── Wire up events ──
        review_btn.click(
            fn=review_pr_stream,
            inputs=[pr_url, depth],
            outputs=[status_out, metrics_out, report_out, pr_title_state, copy_btn],
            show_progress=True,
        )

        pr_url.submit(
            fn=review_pr_stream,
            inputs=[pr_url, depth],
            outputs=[status_out, metrics_out, report_out, pr_title_state, copy_btn],
            show_progress=True,
        )

    return demo


# ─── Module-level theme (must be outside create_demo for __main__ access) ────
_GRADIO_THEME = gr.themes.Base(
    primary_hue=gr.themes.colors.violet,
    neutral_hue=gr.themes.colors.slate,
    font=[gr.themes.GoogleFont("Inter"), "sans-serif"],
)


# ─── Entry Point ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Pre-initialize agents at startup
    _init_agents()

    demo = create_demo()
    demo.queue(max_size=10)
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.getenv("GRADIO_PORT", 7860)),
        share=os.getenv("GRADIO_SHARE", "false").lower() == "true",
        show_error=True,
        theme=_GRADIO_THEME,
        css=CUSTOM_CSS,
    )
