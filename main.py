"""
Main entry point for the Poultry Market AI Agent System
"""
import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from uvicorn import run

from api.scheduler_api import router as scheduler_router
from api.chat_api import router as chat_router
from config.settings import Settings
from database.connection import init_database, close_database
from database.migrations import run_migrations
from services.document_processor import DocumentProcessor
from services.scheduler_service import SchedulerService
from utils.logger import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting Poultry Market AI Agent System...")
    
    # Initialize database
    await init_database()
    await run_migrations()
    
    # Process initial documents if any exist
    doc_processor = DocumentProcessor()
    await doc_processor.process_documents_directory("documents/")
    
    # Start scheduler service
    scheduler = SchedulerService()
    await scheduler.start()
    
    yield
    
    # Shutdown
    logger.info("Shutting down Poultry Market AI Agent System...")
    await scheduler.stop()
    await close_database()


app = FastAPI(
    title="Poultry Market AI Agent System",
    description="AI-powered marketing and communication platform for Poultry Market in Kenya",
    version="1.0.0",
    lifespan=lifespan
)

# Include API routers
app.include_router(scheduler_router, prefix="/api/v1")
app.include_router(chat_router)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Poultry Market AI Agent System",
        "version": "1.0.0",
        "status": "active"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

if __name__ == "__main__":
    settings = Settings()
    run(
        "main:app",
        host="0.0.0.0",
        port=5000,
        reload=False,
        log_level="info"
    )
