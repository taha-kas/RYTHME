"""Shared FastAPI dependencies and template rendering helpers."""

import hashlib
import hmac

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select

from app.config import SECRET_KEY, TEMPLATES_DIR
from app.db import engine
from app.models import Student

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def sign_student_id(student_id: int) -> str:
    value = str(student_id)
    signature = hmac.new(SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()
    return f"{value}.{signature}"


def get_current_student(request: Request, session: Session) -> Student | None:
    token = request.cookies.get("rythme_student", "")
    try:
        student_id, signature = token.split(".", 1)
        expected = hmac.new(SECRET_KEY.encode(), student_id.encode(), hashlib.sha256).hexdigest()
        if hmac.compare_digest(signature, expected):
            return session.get(Student, int(student_id))
    except (ValueError, TypeError):
        pass
    return session.exec(select(Student).order_by(Student.id)).first()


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
