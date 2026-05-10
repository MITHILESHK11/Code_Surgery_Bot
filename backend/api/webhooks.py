import hmac
import hashlib
import json
from fastapi import APIRouter, Request, HTTPException, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.config import settings
from backend.core.database import get_db
from backend.tasks.queue import enqueue_review
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

def verify_github_signature(payload: bytes, signature: str) -> bool:
    """Verify webhook is genuinely from GitHub using HMAC-SHA256."""
    if not signature:
        return False
    expected = hmac.new(
        settings.GITHUB_WEBHOOK_SECRET.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)

@router.post("/github")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    payload_bytes = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    # 1. Security check: Reject unauthorized traffic
    if not verify_github_signature(payload_bytes, signature):
        logger.warning("Invalid webhook signature rejected")
        raise HTTPException(status_code=401, detail="Invalid signature")

    event = request.headers.get("X-GitHub-Event")
    payload = json.loads(payload_bytes)

    logger.info(f"Webhook received: {event}", extra={
        "event": event,
        "action": payload.get("action"),
        "repo": payload.get("repository", {}).get("full_name")
    })

    # 2. Handle Pull Request Events
    if event == "pull_request":
        action = payload.get("action")
        if action in ["opened", "reopened", "synchronize"]:
            # Logic to create/update review record in DB and queue task
            repo_full_name = payload["repository"]["full_name"]
            pr_number = payload["pull_request"]["number"]
            installation_id = payload["installation"]["id"]
            
            # Enqueue the job for the worker service
            await enqueue_review(
                installation_id=installation_id,
                repo_full_name=repo_full_name,
                pr_number=pr_number
            )
        return {"status": "ok"}

    # 3. Handle Installation Events
    if event == "installation":
        # logic to handle app installation/uninstallation
        return {"status": "ok"}

    return {"status": "ignored"}
