"""Shared FastAPI dependencies and template rendering helpers."""

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import TEMPLATES_DIR

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def compute_initials(name: str) -> str:
    """Compute two-letter uppercase initials from a student's name."""
    parts = [part for part in (name or "").strip().split() if part]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    if len(parts) == 1:
        word = parts[0]
        return (word[:2] if len(word) >= 2 else word[0]).upper()
    return "RY"


def render_page(
    request: Request,
    template_name: str,
    context: dict | None = None,
    student_name: str = "Sara",
) -> HTMLResponse:
    """Render a Jinja2 page with common top-bar context."""
    ctx = {
        "student_name": student_name,
        "student_initials": compute_initials(student_name),
        "drawer_open": False,
    }
    if context:
        ctx.update(context)
    return templates.TemplateResponse(request=request, name=template_name, context=ctx)
