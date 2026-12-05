"""Dashboard and study plan routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.deps import render_page

router = APIRouter()


@router.get("/tableau-de-bord", response_class=HTMLResponse)
async def dashboard_page(request: Request) -> HTMLResponse:
    """Serve dashboard Stitch template."""
    return render_page(request, "pages/dashboard.html")


@router.get("/plan", response_class=HTMLResponse)
async def plan_page(request: Request, imprevu: int = 0) -> HTMLResponse:
    """Serve weekly plan Stitch template, optionally with chat drawer open."""
    return render_page(request, "pages/plan.html", {"drawer_open": bool(imprevu)})


@router.get("/plan/imprevu", response_class=HTMLResponse)
async def plan_incident_page(request: Request) -> HTMLResponse:
    """Serve weekly plan with incident chat drawer pre-opened."""
    return render_page(request, "pages/plan.html", {"drawer_open": True})
