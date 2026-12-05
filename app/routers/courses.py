"""Courses and chapter reading routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.deps import render_page

router = APIRouter()


@router.get("/cours", response_class=HTMLResponse)
async def courses_page(request: Request) -> HTMLResponse:
    """Serve courses catalog Stitch template."""
    return render_page(request, "pages/courses.html")


@router.get("/cours/{module_id}/chapitre/{chapter_n}", response_class=HTMLResponse)
async def course_chapter_page(
    request: Request, module_id: int, chapter_n: int
) -> HTMLResponse:
    """Serve course chapter reading Stitch template."""
    return render_page(
        request,
        "pages/course_chapter.html",
        {"module_id": module_id, "chapter_n": chapter_n},
    )
