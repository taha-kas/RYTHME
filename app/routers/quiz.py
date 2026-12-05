"""Quiz routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.deps import render_page

router = APIRouter()


@router.get("/quiz", response_class=HTMLResponse)
async def quiz_index(request: Request) -> HTMLResponse:
    """Serve quiz results Stitch template during Phase 0."""
    return render_page(request, "pages/quiz_results.html")


@router.get("/quiz/{quiz_id}/resultats", response_class=HTMLResponse)
async def quiz_results_page(request: Request, quiz_id: int) -> HTMLResponse:
    """Serve quiz results Stitch template."""
    return render_page(request, "pages/quiz_results.html", {"quiz_id": quiz_id})
