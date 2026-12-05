"""Dashboard and study plan routes."""

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from app.db import engine
from app.deps import get_current_student, render_page
from app.models import Module, PlanEvent, ProgressEvent, Proposal

router = APIRouter()


@router.get("/tableau-de-bord", response_class=HTMLResponse)
async def dashboard_page(request: Request) -> HTMLResponse:
    """Show the seeded student's current schedule and learning progress."""
    with Session(engine) as session:
        student = get_current_student(request, session)
        if not student:
            return render_page(request, "pages/dashboard.html")
        modules = session.exec(select(Module).where(Module.student_id == student.id).order_by(Module.id)).all()
        events = session.exec(select(PlanEvent).where(PlanEvent.student_id == student.id).order_by(PlanEvent.start)).all()
        proposals = session.exec(select(Proposal).where(Proposal.student_id == student.id, Proposal.status == "pending")).all()
        progress = session.exec(select(ProgressEvent).where(ProgressEvent.student_id == student.id)).all()
        by_module = {module.id: [] for module in modules}
        for event in progress:
            by_module.setdefault(event.module_id, []).append(event)
        branches = []
        for module in modules:
            history = by_module.get(module.id, [])
            verified = any(event.source == "verified" for event in history)
            growing = bool(history) or module.progress > 0
            state = "Fleurie · acquis vérifié" if verified else ("Pousse · activité commencée" if growing else "À commencer")
            branches.append({
                "name": module.name,
                "state": state,
                "mark": state,
                "growing": growing,
                "verified": verified,
                "explanation": next((event.note for event in reversed(history) if event.note), f"Progression du module : {module.progress} %" if growing else "Aucune activité terminée pour le moment."),
            })
        today_events = [event for event in events if event.start.date().isoformat() == "2026-12-05"]
        focus_module = next((module for module in modules if module.name == "Python pour la data"), modules[0] if modules else None)
        average = round(sum(module.progress for module in modules) / len(modules)) if modules else 0
        context = {
            "student_name": student.name,
            "progression": average,
            "today_events": today_events,
            "pending_proposals": proposals,
            "focus_module": focus_module,
            "branches": branches,
            "tree_title": f"Parcours de formation {student.program}",
            "tree_enabled": student.tree_enabled,
        }
        return render_page(request, "pages/dashboard.html", context, student_name=student.name)


@router.post("/parcours/arbre")
async def toggle_learning_tree(request: Request, enabled: bool = Form(False)):
    with Session(engine) as session:
        student = get_current_student(request, session)
        if student:
            student.tree_enabled = enabled
            session.add(student)
            session.commit()
    return RedirectResponse("/tableau-de-bord", status_code=303)


@router.get("/plan", response_class=HTMLResponse)
async def plan_page(request: Request, imprevu: int = 0) -> HTMLResponse:
    """Serve weekly plan Stitch template, optionally with chat drawer open."""
    return render_page(request, "pages/plan.html", {"drawer_open": bool(imprevu)})


@router.get("/plan/imprevu", response_class=HTMLResponse)
async def plan_incident_page(request: Request) -> HTMLResponse:
    """Serve weekly plan with incident chat drawer pre-opened."""
    return render_page(request, "pages/plan.html", {"drawer_open": True})
