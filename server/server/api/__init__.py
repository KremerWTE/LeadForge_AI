"""API route modules."""
from fastapi import APIRouter

from server.api import leads, enrichment, pages, outreach, pipeline, import_routes, discovery, communication

api_router = APIRouter()

api_router.include_router(leads.router, prefix="/leads", tags=["leads"])
api_router.include_router(enrichment.router, prefix="/leads", tags=["enrichment"])
api_router.include_router(pages.router, prefix="/leads", tags=["pages"])
api_router.include_router(outreach.router, prefix="/leads", tags=["outreach"])
api_router.include_router(pipeline.router, prefix="/pipeline", tags=["pipeline"])
api_router.include_router(import_routes.router, prefix="/import", tags=["import"])
api_router.include_router(discovery.router, prefix="/discovery", tags=["discovery"])
api_router.include_router(communication.router)
