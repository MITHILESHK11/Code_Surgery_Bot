from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from backend.core.database import get_db
import time

router = APIRouter()

@router.get("/")
async def health_check(db: AsyncSession = Depends(get_db)):
    """
    Health check for GCP probes.
    Verifies DB connectivity.
    """
    start_time = time.time()
    try:
        # Check DB connection
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    
    return {
        "status": "healthy" if db_status == "connected" else "unhealthy",
        "database": db_status,
        "latency_ms": round((time.time() - start_time) * 1000, 2),
        "version": "1.0.0"
    }
