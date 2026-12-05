"""Onboarding and diagnostic routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.deps import render_page

router = APIRouter()


@router.get("/inscription", include_in_schema=False)
async def onboarding_index() -> RedirectResponse:
    """Redirect onboarding root to step 3 Stitch screen during Phase 0."""
    return RedirectResponse(url="/inscription/3", status_code=302)


@router.get("/inscription/3", response_class=HTMLResponse)
async def onboarding_step_documents(request: Request) -> HTMLResponse:
    """Serve step 3 (Documents) Stitch template."""
    return render_page(request, "pages/onboarding_documents.html")


@router.get("/diagnostic", response_class=HTMLResponse)
async def diagnostic_page(request: Request) -> HTMLResponse:
    """Serve formation diagnostic Stitch template."""
    return render_page(request, "pages/diagnostic.html")
