import json
import logging
import os
from backend.core.config import settings

logger = logging.getLogger(__name__)

# Try to initialize GCP Cloud Tasks, fallback to logging mock for local dev
try:
    from google.cloud import tasks_v2
    client = tasks_v2.CloudTasksClient()
    GCP_AVAILABLE = True
except Exception as e:
    logger.warning(f"Cloud Tasks not available locally: {e}. Using mock queue.")
    GCP_AVAILABLE = False

async def enqueue_review(
    installation_id: int,
    repo_full_name: str,
    pr_number: int,
    review_depth: str = "standard"
):
    """Publish a review job. Uses Cloud Tasks in Prod, Logger in Dev."""
    
    payload = {
        "installation_id": installation_id,
        "repo_full_name": repo_full_name,
        "pr_number": pr_number,
        "review_depth": review_depth
    }

    if GCP_AVAILABLE and os.getenv("GCP_PROJECT_ID"):
        parent = client.queue_path(
            settings.GCP_PROJECT_ID,
            settings.GCP_REGION,
            "review-queue"
        )
        task = {
            "http_request": {
                "http_method": 1, # POST
                "url": f"{settings.WORKER_URL}/process",
                "headers": {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {settings.WORKER_SECRET}"
                },
                "body": json.dumps(payload).encode()
            }
        }
        response = client.create_task(parent=parent, task=task)
        logger.info(f"Enqueued Cloud Task: {response.name}")
        return response
    else:
        # Mock behavior for local development
        logger.info(f"MOCK QUEUE: Review requested for {repo_full_name}#{pr_number}")
        logger.info(f"MOCK PAYLOAD: {payload}")
        return {"status": "mocked", "payload": payload}
