"""
Custom AI Service - Main Application
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.core.config import settings
from app.core.logging_config import setup_logging
from app.api.routes import chat, training, document, health, admin
from app.services.model_loader import ModelLoader
from app.db.database import init_db

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting Custom AI Service...")

    await init_db()
    logger.info("Database initialized")

    model_loader = ModelLoader()
    await model_loader.load_models()
    app.state.model_loader = model_loader
    logger.info("Models loaded successfully")

    yield

    logger.info("Shutting down Custom AI Service...")


app = FastAPI(
    title="Custom AI Service",
    description="Self-training AI system for custom knowledge",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

app.include_router(health.router, tags=["Health"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["Chat"])
app.include_router(document.router, prefix="/api/v1/documents", tags=["Documents"])
app.include_router(training.router, prefix="/api/v1/training", tags=["Training"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])


@app.get("/")
async def root():
    return {
        "service": "Custom AI Service",
        "version": "1.0.0",
        "status": "running"
    }

