"""
Code Surgery Bot — Production FastAPI Backend
REST API with async support, webhook handling, and full CORS
"""

from __future__ import annotations

import os
import sys
import uuid
import logging
import asyncio
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
import uvicorn

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv()

from src.agents.pr_analyzer import PRAnalyzerAgent
from src.agents.coordinator import CoordinatorAgent
from src.agents.report_generator import ReportGeneratorAgent
from src.models.llm_client import LLMClient

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ─── Global Agents ────────────────────────────────────────────────────────────
_pr_analyzer: Optional[PRAnalyzerAgent] = None
_coordinator: Optional[CoordinatorAgent] = None
_report_generator: Optional[ReportGeneratorAgent] = None

# In-memory job store (replace with Redis in production)
_jobs: Dict[str, Dict[str, Any]] = {}


def _init_agents():
    global _pr_analyzer, _coordinator, _report_generator
    llm_client = LLMClient()
    _pr_analyzer = PRAnalyzerAgent()
    _coordinator = CoordinatorAgent(llm_client)
    _report_generator = ReportGeneratorAgent(llm_client)
    logger.info("✅ All agents initialized")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle"""
    logger.info("🚀 Starting Code Surgery Bot API...")
    try:
        _init_agents()
    except Exception as e:
        logger.error(f"Agent init failed: {e} — some endpoints may not work")
    yield
    logger.info("🛑 Shutting down Code Surgery Bot API")


# ─── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="🔬 Code Surgery Bot API",
    description=(
        "Autonomous multi-agent AI system for GitHub PR code reviews.\n\n"
        "Powered by AMD MI300X + ROCm + CrewAI + Gemini Flash.\n\n"
        "Built for **AMD Developer Hackathon 2025**."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Schemas ──────────────────────────────────────────────────────────────────
class ReviewRequest(BaseModel):
    pr_url: str = Field(..., description="Full GitHub Pull Request URL")
    depth: Optional[str] = Field("standard", description="Review depth: quick | standard | deep")
    post_comment: Optional[bool] = Field(False, description="Post review as GitHub comment")

    @field_validator("pr_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if "github.com" not in v or "/pull/" not in v:
            raise ValueError("Must be a valid GitHub PR URL")
        return v.strip()


class ReviewResponse(BaseModel):
    job_id: str
    pr_number: int
    pr_title: str
    score: int
    verdict: str
    total_files: int
    total_findings: int
    report: str
    elapsed_seconds: float
    timestamp: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str  # pending | running | done | failed
    result: Optional[ReviewResponse] = None
    error: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    version: str
    backend: str
    agents_ready: bool
    timestamp: str


class WebhookPayload(BaseModel):
    action: Optional[str] = None
    pull_request: Optional[Dict[str, Any]] = None
    repository: Optional[Dict[str, Any]] = None


# ─── Endpoints ────────────────────────────────────────────────────────────────
@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Health check + system status"""
    backend = "unknown"
    try:
        if _coordinator:
            backend = _coordinator.llm.backend
    except Exception:
        pass

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        backend=backend,
        agents_ready=_pr_analyzer is not None,
        timestamp=datetime.utcnow().isoformat() + "Z",
    )


@app.post("/review", response_model=ReviewResponse, tags=["Review"])
async def review_pr(request: ReviewRequest):
    """
    Synchronous PR review — runs all agents and returns the full report.

    This is the primary endpoint for the demo.
    For large PRs (>20 files), use `/review/async` instead.
    """
    if not _pr_analyzer:
        raise HTTPException(status_code=503, detail="Agents not initialized. Check server logs.")

    import time
    start = time.time()
    job_id = str(uuid.uuid4())[:8]

    logger.info(f"[{job_id}] Starting review: {request.pr_url}")

    try:
        # Step 1: Analyze PR
        pr_data = _pr_analyzer.analyze(request.pr_url)

        # Step 2: Coordinate agents
        consolidated = _coordinator.coordinate(pr_data, parallel=True)

        # Step 3: Generate report
        report_md = _report_generator.generate(consolidated)
        findings = consolidated.get("findings", [])
        score = _report_generator._calculate_score(findings)
        verdict = _report_generator._determine_verdict(score)

        # Optionally post GitHub comment
        if request.post_comment:
            try:
                from src.github.pr_fetcher import PRFetcher
                fetcher = PRFetcher()
                fetcher.post_review(request.pr_url, report_md)
                logger.info(f"[{job_id}] Posted review comment on GitHub")
            except Exception as e:
                logger.warning(f"[{job_id}] Could not post GitHub comment: {e}")

        elapsed = round(time.time() - start, 2)
        logger.info(f"[{job_id}] Done in {elapsed}s — Score: {score}, Verdict: {verdict}")

        return ReviewResponse(
            job_id=job_id,
            pr_number=pr_data.get("pr_number", 0),
            pr_title=pr_data.get("title", ""),
            score=score,
            verdict=verdict,
            total_files=len(pr_data.get("processed_files", [])),
            total_findings=len(findings),
            report=report_md,
            elapsed_seconds=elapsed,
            timestamp=datetime.utcnow().isoformat() + "Z",
        )

    except Exception as e:
        logger.error(f"[{job_id}] Review failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/review/async", tags=["Review"])
async def review_pr_async(request: ReviewRequest, background_tasks: BackgroundTasks):
    """
    Asynchronous PR review — returns a job_id immediately.
    Poll `/jobs/{job_id}` for status and results.
    """
    if not _pr_analyzer:
        raise HTTPException(status_code=503, detail="Agents not initialized.")

    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"status": "pending", "result": None, "error": None}

    async def _run_review():
        import time
        _jobs[job_id]["status"] = "running"
        start = time.time()
        try:
            pr_data = await asyncio.to_thread(_pr_analyzer.analyze, request.pr_url)
            consolidated = await asyncio.to_thread(_coordinator.coordinate, pr_data, True)
            report_md = await asyncio.to_thread(_report_generator.generate, consolidated)
            findings = consolidated.get("findings", [])
            score = _report_generator._calculate_score(findings)
            verdict = _report_generator._determine_verdict(score)
            elapsed = round(time.time() - start, 2)
            _jobs[job_id]["status"] = "done"
            _jobs[job_id]["result"] = {
                "job_id": job_id,
                "pr_number": pr_data.get("pr_number", 0),
                "pr_title": pr_data.get("title", ""),
                "score": score,
                "verdict": verdict,
                "total_files": len(pr_data.get("processed_files", [])),
                "total_findings": len(findings),
                "report": report_md,
                "elapsed_seconds": elapsed,
                "timestamp": datetime.utcnow().isoformat() + "Z",
            }
        except Exception as e:
            logger.error(f"Async review failed: {e}", exc_info=True)
            _jobs[job_id]["status"] = "failed"
            _jobs[job_id]["error"] = str(e)

    background_tasks.add_task(_run_review)
    return {"job_id": job_id, "status": "pending", "message": f"Review queued. Poll /jobs/{job_id}"}


@app.get("/jobs/{job_id}", response_model=JobStatusResponse, tags=["Review"])
async def get_job_status(job_id: str):
    """Poll the status of an async review job"""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    job = _jobs[job_id]
    return JobStatusResponse(**job, job_id=job_id)


@app.post("/webhook", tags=["GitHub Integration"])
async def github_webhook(
    payload: dict,
    background_tasks: BackgroundTasks,
    x_github_event: Optional[str] = Header(None),
):
    """
    GitHub Webhook endpoint.

    Configure in your repo: Settings → Webhooks → Add webhook
    - Payload URL: https://your-server/webhook
    - Content type: application/json
    - Events: Pull requests
    """
    logger.info(f"Webhook received: event={x_github_event}")

    if x_github_event == "pull_request":
        action = payload.get("action")
        if action in ("opened", "synchronize", "reopened"):
            pr_url = payload.get("pull_request", {}).get("html_url")
            if pr_url and _pr_analyzer:
                job_id = str(uuid.uuid4())
                _jobs[job_id] = {"status": "pending", "result": None, "error": None}

                async def _webhook_review():
                    import time
                    _jobs[job_id]["status"] = "running"
                    start = time.time()
                    try:
                        pr_data = await asyncio.to_thread(_pr_analyzer.analyze, pr_url)
                        consolidated = await asyncio.to_thread(_coordinator.coordinate, pr_data, True)
                        report_md = await asyncio.to_thread(_report_generator.generate, consolidated)
                        findings = consolidated.get("findings", [])
                        score = _report_generator._calculate_score(findings)
                        verdict = _report_generator._determine_verdict(score)

                        # Post comment back to GitHub
                        from src.github.pr_fetcher import PRFetcher
                        fetcher = PRFetcher()
                        fetcher.post_review(pr_url, report_md)

                        elapsed = round(time.time() - start, 2)
                        _jobs[job_id]["status"] = "done"
                        logger.info(f"Webhook review done in {elapsed}s — {score}/100 {verdict}")
                    except Exception as e:
                        logger.error(f"Webhook review failed: {e}", exc_info=True)
                        _jobs[job_id]["status"] = "failed"
                        _jobs[job_id]["error"] = str(e)

                background_tasks.add_task(_webhook_review)
                logger.info(f"Webhook review queued for {pr_url} (job={job_id})")
                return {"status": "queued", "job_id": job_id, "pr_url": pr_url}

    return {"status": "ignored", "event": x_github_event}


@app.get("/", tags=["System"])
async def root():
    """API root — links to docs"""
    return {
        "name": "🔬 Code Surgery Bot API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "review": "POST /review",
        "hackathon": "AMD Developer Hackathon 2025",
    }


# ─── Entry Point ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    workers = int(os.getenv("WORKERS", 1))
    uvicorn.run(
        "app.fastapi_backend:app",
        host="0.0.0.0",
        port=port,
        workers=workers,
        reload=os.getenv("DEBUG", "false").lower() == "true",
        log_level="info",
    )
