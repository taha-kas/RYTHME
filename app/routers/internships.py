"""Internships routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.deps import render_page

router = APIRouter()


@router.get("/stages", response_class=HTMLResponse)
async def internships_page(request: Request) -> HTMLResponse:
    """Serve internships offers Stitch template."""
    return render_page(request, "pages/internships.html")
