import os
import sys
import logging
import traceback
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 1. Setup Logging (Visible in GCP Logs Explorer)
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("backend")

# 2. Add current directory to path for robust imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

app = FastAPI(title="Code Surgery Bot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Robust Route Imports
try:
    from api import health, webhooks, auth
    app.include_router(health.router, prefix="/health", tags=["System"])
    app.include_router(webhooks.router, prefix="/webhooks", tags=["GitHub"])
except Exception as e:
    logger.error(f"❌ CRITICAL: Failed to load API routers: {e}")
    traceback.print_exc()

@app.get("/")
@app.get("/healthz") # Cloud Run Standard
async def health_check():
    return {"status": "ok", "service": "backend"}

if __name__ == "__main__":
    # 4. Dynamic Port Binding (CRITICAL for Cloud Run)
    port = int(os.environ.get("PORT", 8080))
    logger.info(f"🚀 Starting Backend on port {port}")
    try:
        uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
    except Exception as e:
        logger.error(f"💥 Server crashed: {e}")
        traceback.print_exc()
