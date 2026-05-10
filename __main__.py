"""
Code Surgery Bot — Main Entry Point

Usage:
    python -m code_surgery_bot               # Launch Gradio UI (default)
    python -m code_surgery_bot --api         # Launch FastAPI backend
    python -m code_surgery_bot --review <url> # CLI review
    python -m code_surgery_bot --both        # Launch both (UI + API)
"""

import os
import sys
import argparse
import logging

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

ASCII_BANNER = r"""
  ____          _        ____                                   ____        _
 / ___|___   __| | ___  / ___| _   _ _ __ __ _  ___ _ __ _   | __ )  ___ | |_
| |   / _ \ / _` |/ _ \ \___ \| | | | '__/ _` |/ _ \ '__| | |  _ \ / _ \| __|
| |__| (_) | (_| |  __/  ___) | |_| | | | (_| |  __/ |  | |_| |_) | (_) | |_
 \____\___/ \__,_|\___| |____/ \__,_|_|  \__, |\___|_|  \__, |____/ \___/ \__|
                                          |___/           |___/

  🔬 Autonomous Multi-Agent AI for GitHub PR Code Reviews
  🔴 AMD MI300X + ROCm | 🤖 CrewAI | ✨ Gemini Flash | 🐙 PyGithub
  🏆 AMD Developer Hackathon 2025
"""


def launch_gradio():
    """Launch the Gradio demo UI"""
    print(ASCII_BANNER)
    logger.info("🚀 Launching Gradio UI on http://localhost:7860")
    from app.gradio_app import create_demo, _init_agents
    _init_agents()
    demo = create_demo()
    demo.queue(max_size=10)
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.getenv("GRADIO_PORT", 7860)),
        share=os.getenv("GRADIO_SHARE", "false").lower() == "true",
        show_error=True,
    )


def launch_api():
    """Launch the FastAPI REST backend"""
    print(ASCII_BANNER)
    logger.info("🚀 Launching FastAPI backend on http://localhost:8000")
    import uvicorn
    uvicorn.run(
        "app.fastapi_backend:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        workers=int(os.getenv("WORKERS", 1)),
        reload=os.getenv("DEBUG", "false").lower() == "true",
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )


def launch_both():
    """Launch both Gradio and FastAPI in parallel processes"""
    import multiprocessing

    print(ASCII_BANNER)
    logger.info("🚀 Launching both Gradio UI + FastAPI backend")

    p_gradio = multiprocessing.Process(target=launch_gradio)
    p_api = multiprocessing.Process(target=launch_api)

    p_gradio.start()
    p_api.start()

    try:
        p_gradio.join()
        p_api.join()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        p_gradio.terminate()
        p_api.terminate()


def cli_review(pr_url: str, depth: str = "standard"):
    """Command-line review (no UI)"""
    import time
    print(ASCII_BANNER)
    print(f"🔍 Reviewing PR: {pr_url}")
    print(f"📊 Depth: {depth}")
    print("-" * 60)

    from src.models.llm_client import LLMClient
    from src.agents.pr_analyzer import PRAnalyzerAgent
    from src.agents.coordinator import CoordinatorAgent
    from src.agents.report_generator import ReportGeneratorAgent

    start = time.time()

    llm_client = LLMClient()
    pr_analyzer = PRAnalyzerAgent()
    coordinator = CoordinatorAgent(llm_client)
    report_generator = ReportGeneratorAgent(llm_client)

    print("📋 Step 1/3: Fetching PR from GitHub...")
    pr_data = pr_analyzer.analyze(pr_url)
    files = len(pr_data.get("processed_files", []))
    print(f"   ✅ Fetched: '{pr_data.get('title')}' ({files} files)")

    print(f"🤖 Step 2/3: Running agents on {files} files...")
    consolidated = coordinator.coordinate(pr_data, parallel=True)
    findings = consolidated.get("findings", [])
    print(f"   ✅ Found {len(findings)} issues")

    print("📝 Step 3/3: Generating report...")
    report_md = report_generator.generate(consolidated)
    score = report_generator._calculate_score(findings)
    verdict = report_generator._determine_verdict(score)

    elapsed = round(time.time() - start, 2)
    print(f"\n{'='*60}")
    print(f"✅ Review Complete in {elapsed}s")
    print(f"📊 Score: {score}/100 | Verdict: {verdict.upper()}")
    print(f"{'='*60}\n")
    print(report_md)


def main():
    parser = argparse.ArgumentParser(
        description="🔬 Code Surgery Bot — Autonomous AI PR Reviewer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--api", action="store_true", help="Launch FastAPI REST backend")
    parser.add_argument("--both", action="store_true", help="Launch both Gradio UI + FastAPI")
    parser.add_argument("--review", metavar="PR_URL", help="Run CLI review of a PR URL")
    parser.add_argument("--depth", default="standard", choices=["quick", "standard", "deep"],
                        help="Review depth (default: standard)")

    args = parser.parse_args()

    if args.review:
        cli_review(args.review, args.depth)
    elif args.api:
        launch_api()
    elif args.both:
        launch_both()
    else:
        launch_gradio()


if __name__ == "__main__":
    main()
