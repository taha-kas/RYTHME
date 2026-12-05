"""Project workspace routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.deps import render_page

router = APIRouter()


@router.get("/projets", response_class=HTMLResponse)
async def projects_index(request: Request) -> HTMLResponse:
    """Serve project workspace Stitch template."""
    return render_page(request, "pages/project_detail.html", {"project_id": 1})


@router.get("/projets/{project_id}", response_class=HTMLResponse)
async def project_detail_page(request: Request, project_id: int) -> HTMLResponse:
    """Serve project workspace Stitch template for a specific project."""
    return render_page(
        request, "pages/project_detail.html", {"project_id": project_id}
    )
