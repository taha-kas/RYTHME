"""Courses and chapter reading routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.db import engine
from app.deps import get_current_student, render_page
from app.models import Chapter, Exercise, Module

router = APIRouter()


@router.get("/cours", response_class=HTMLResponse)
async def courses_page(request: Request) -> HTMLResponse:
    """Load module cards and learning progress from SQLite."""
    with Session(engine) as session:
        student = get_current_student(request, session)
        modules = session.exec(select(Module).where(Module.student_id == student.id).order_by(Module.id)).all() if student else []
        cards = []
        for module in modules:
            chapters = session.exec(select(Chapter).where(Chapter.module_id == module.id)).all()
            count = sum(len(session.exec(select(Exercise).where(Exercise.chapter_id == chapter.id)).all()) for chapter in chapters)
            cards.append({"category": "autoformation" if module.origin == "self_study" else "ecole", "origin_label": "Autoformation" if module.origin == "self_study" else "École", "title": module.name, "meta": f"{len(chapters)} chapitres · {count} exercices" if chapters else "Contenu en préparation", "progress": module.progress, "href": f"/cours/{module.id}/chapitre/3" if chapters else "/cours"})
        return render_page(request, "pages/courses.html", {"module_cards": cards, "student_name": f"{student.program} · {student.school}" if student else "Big Data · ENSA Berrechid"}, student_name=student.name if student else "Sara")


@router.get("/cours/{module_id}/chapitre/{chapter_n}", response_class=HTMLResponse)
async def course_chapter_page(
    request: Request, module_id: int, chapter_n: int
) -> HTMLResponse:
    """Serve course chapter reading Stitch template."""
    with Session(engine) as session:
        student = get_current_student(request, session)
        module = session.get(Module, module_id)
        chapter = session.exec(select(Chapter).where(Chapter.module_id == module_id, Chapter.n == chapter_n)).first()
        chapters = session.exec(select(Chapter).where(Chapter.module_id == module_id).order_by(Chapter.n)).all() if module else []
        exercises = session.exec(select(Exercise).where(Exercise.chapter_id == chapter.id)).all() if chapter else []
        context = {"module_id": module_id, "chapter_n": chapter_n, "module": module, "chapter": chapter, "chapter_rows": [(item.n, f"{item.n}. {item.title}") for item in chapters], "exercises": exercises}
        return render_page(request, "pages/course_chapter.html", context, student_name=student.name if student else "Sara")
