import os
import sys
import logging
import traceback
import uvicorn
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

# 1. Path setup
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("worker")

app = FastAPI(title="Code Surgery Bot Worker")

# 2. Lazy Import of Agents to avoid startup timeout
_coordinator = None

def get_coordinator():
    global _coordinator
    if _coordinator is None:
        from agents.coordinator import CoordinatorAgent
        _coordinator = CoordinatorAgent()
    return _coordinator

class ReviewJob(BaseModel):
    installation_id: int
    repo_full_name: str
    pr_number: int
    review_depth: str = "standard"

@app.get("/")
@app.get("/healthz")
async def health():
    return {"status": "ok", "service": "worker"}

@app.post("/process")
async def process_review(job: ReviewJob, authorization: str = Header(None)):
    worker_secret = os.getenv("WORKER_SECRET", "placeholder")
    if authorization != f"Bearer {worker_secret}":
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        from agents.coordinator import run_review_pipeline
        result = await run_review_pipeline(
            installation_id=job.installation_id,
            owner=job.repo_full_name.split("/")[0],
            repo=job.repo_full_name.split("/")[1],
            pr_number=job.pr_number
        )
        return {"status": "success", "score": getattr(result, 'quality_score', 0)}
    except Exception as e:
        logger.error(f"❌ Worker Logic Error: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # 3. Dynamic Port Binding (CRITICAL)
    port = int(os.environ.get("PORT", 8081))
    logger.info(f"👷 Starting Worker Health Server on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
