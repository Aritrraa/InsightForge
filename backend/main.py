from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

load_dotenv()

from core.config import settings
from core.logger import setup_logging

setup_logging()

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from utils.rate_limiter import limiter

from auth.auth_router import router as auth_router
from uploads.upload_router import router as upload_router
from analytics.analytics_router import router as analytics_router
from forecasting.forecast_router import router as forecast_router
from sentiment.sentiment_router import router as sentiment_router
from anomaly.anomaly_router import router as anomaly_router
from rag.rag_router import router as rag_router
from agents.agents_router import router as agents_router
from reports.reports_router import router as reports_router
from api.v1.investigations import router as api_investigations_router
from api.v1.executions import router as api_executions_router
from api.v1.evidence import router as api_evidence_router
from api.v1.sse import router as api_sse_router
from api.v1.investigation_reports import router as api_investigation_reports_router
from api.v1.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Removed alembic from here to avoid deadlocks.
    
    # Thread-safe global initialization
    import chromadb
    app.state.chroma_client = chromadb.PersistentClient(path="./chroma_db")
    
    # Abandoned Execution Recovery
    from database.connection import SessionLocal
    from database.models import Execution
    from sqlalchemy import update
    import datetime
    import logging
    
    startup_logger = logging.getLogger("insightforge.startup")

    try:
        db = SessionLocal()
        # Mark running executions as INTERRUPTED on startup
        threshold = datetime.datetime.utcnow() - datetime.timedelta(minutes=5)
        stmt = (
            update(Execution)
            .where(Execution.status.in_(["RECEIVED", "PLANNING", "RUNNING", "EXECUTING", "COLLECTING_EVIDENCE", "SYNTHESIZING"]))
            .where(Execution.started_at < threshold)
            .values(
                status="FAILED",
                completed_at=datetime.datetime.utcnow(),
                error_metadata={"errors": ["EXECUTION_INTERRUPTED"]}
            )
        )
        result = db.execute(stmt)
        db.commit()
        recovered_count = result.rowcount
        if recovered_count > 0:
            startup_logger.warning(f"Recovered {recovered_count} stale execution(s) on startup")
        else:
            startup_logger.info("No stale executions found on startup")
            
        # Stale Report Recovery
        from database.models import Report
        report_stmt = (
            update(Report)
            .where(Report.status == "GENERATING")
            .where(Report.created_at < threshold)
            .values(
                status="FAILED",
                completed_at=datetime.datetime.utcnow(),
                generation_error="GENERATION_INTERRUPTED_BY_SERVER_RESTART"
            )
        )
        report_result = db.execute(report_stmt)
        db.commit()
        recovered_reports = report_result.rowcount
        if recovered_reports > 0:
            startup_logger.warning(f"Recovered {recovered_reports} stale report(s) on startup")
            
    except Exception as e:
        startup_logger.error(f"Stale recovery failed: {e}")
    finally:
        db.close()
        
    print("SUCCESS: InsightForge AI backend started")
    print("SUCCESS: Database tables and singletons initialized")
    yield
    print("InsightForge AI shutting down...")


app = FastAPI(
    title="InsightForge AI",
    description="Multi-Agent Business Intelligence & Decision Copilot",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from asgi_correlation_id import CorrelationIdMiddleware, correlation_id

app.add_middleware(CorrelationIdMiddleware)

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": "HTTP_ERROR",
                "message": str(exc.detail),
                "details": {},
                "request_id": correlation_id.get() or "unknown"
            }
        }
    )

from fastapi.encoders import jsonable_encoder

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Invalid request parameters",
                "details": jsonable_encoder(exc.errors()),
                "request_id": correlation_id.get() or "unknown"
            }
        }
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An internal server error occurred",
                "details": {},
                "request_id": correlation_id.get() or "unknown"
            }
        }
    )

from starlette.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

app.include_router(auth_router)
app.include_router(upload_router)
app.include_router(analytics_router)
app.include_router(forecast_router)
app.include_router(sentiment_router)
app.include_router(anomaly_router)
app.include_router(rag_router)
app.include_router(agents_router)
app.include_router(reports_router)
# Phase 3 & Production APIs
app.include_router(api_investigations_router, prefix="/api/v1")
app.include_router(api_investigation_reports_router, prefix="/api/v1")
app.include_router(api_executions_router, prefix="/api/v1")
app.include_router(api_evidence_router, prefix="/api/v1")
app.include_router(api_sse_router, prefix="/api/v1")
app.include_router(health_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {"app": "InsightForge AI", "version": "1.0.0", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)