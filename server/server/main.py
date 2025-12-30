"""
LeadForge API - Main Application

FastAPI application for the lead management and AI page generation system.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.config import get_settings
from server.api import api_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting LeadForge API...")
    yield
    logger.info("Shutting down LeadForge API...")


# Create FastAPI app
app = FastAPI(
    title="LeadForge API",
    description="""
LeadForge is a lead management and AI-powered landing page generation system.

## Features

- **Lead Management**: CRUD operations for leads with deduplication
- **Enrichment**: Track enrichment data snapshots over time
- **Scoring**: Transparent heuristic scoring (0-100) with reason codes
- **Page Generation**: AI-generated personalized landing pages
- **Outreach Tracking**: Log outreach touches and track engagement
- **Pipeline Management**: Kanban-style pipeline with stage history

## Authentication

Currently, the API is open for development. Production deployments
should add authentication middleware.
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "LeadForge API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )
