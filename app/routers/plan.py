"""Dashboard and study plan routes."""

from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlmodel import Session, select

from app.config import DEMO_NOW
from app.db import engine
from app.deps import get_current_student, render_page
from app.models import Module, PlanEvent, PlanVersion, ProgressEvent, Proposal
from app.services.rest_rules import RestRuleViolation, validate_plan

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
        proposals = session.exec(select(Proposal).where(Proposal.student_id == student.id, Proposal.status == "pending").order_by(Proposal.created_at.desc())).all()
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
    """Show a pending plan proposal or the saved events for the selected week."""
    with Session(engine) as session:
        student = get_current_student(request, session)
        if not student:
            return render_page(request, "pages/plan.html", {"drawer_open": bool(imprevu)})
        proposals = session.exec(select(Proposal).where(Proposal.student_id == student.id, Proposal.kind == "plan").order_by(Proposal.created_at.desc())).all()
        proposal = next((item for item in proposals if item.status == "pending" and item.payload.get("events")), None)
        if proposal:
            week_start = date.fromisoformat(proposal.payload["week_start"])
            all_events = [dict(item, start=datetime.fromisoformat(item["start"]), end=datetime.fromisoformat(item["end"])) for item in proposal.payload["events"]]
        else:
            accepted = next((item for item in proposals if item.status == "accepted" and item.payload.get("week_start")), None)
            demo_day = datetime.fromisoformat(DEMO_NOW).date()
            week_start = date.fromisoformat(accepted.payload["week_start"]) if accepted else demo_day - timedelta(days=demo_day.weekday())
            month_start = week_start.replace(day=1)
            grid_start = month_start - timedelta(days=month_start.weekday())
            grid_end = grid_start + timedelta(days=42)
            saved_events = session.exec(select(PlanEvent).where(PlanEvent.student_id == student.id, PlanEvent.start >= datetime.combine(grid_start, time.min, tzinfo=timezone.utc), PlanEvent.start < datetime.combine(grid_end, time.min, tzinfo=timezone.utc)).order_by(PlanEvent.start)).all()
            all_events = [{"type": item.type, "title": item.title, "start": item.start, "end": item.end, "module_id": item.module_id, "status": item.status} for item in saved_events]
        week_end = week_start + timedelta(days=7)
        events = [event for event in all_events if week_start <= event["start"].date() < week_end]
        days = []
        day_names = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")
        for offset in range(7):
            day = week_start + timedelta(days=offset)
            day_events = [event for event in events if event["start"].date() == day]
            days.append({"date": day, "label": f"{day_names[offset]} {day.day}", "events": day_events})
        month_start = week_start.replace(day=1)
        grid_start = month_start - timedelta(days=month_start.weekday())
        month_days = []
        for offset in range(42):
            day = grid_start + timedelta(days=offset)
            month_days.append({"date": day, "in_month": day.month == month_start.month, "events": [event for event in all_events if event["start"].date() == day]})
        french_months = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")
        context = {"drawer_open": bool(imprevu), "student_name": student.name, "week_start": week_start, "days": days, "month_days": month_days, "month_name": f"{french_months[month_start.month - 1]} {month_start.year}", "proposal": proposal}
        return render_page(request, "pages/plan.html", context, student_name=student.name)


@router.get("/plan/export.ics")
async def export_plan(request: Request) -> Response:
    """Export the student's saved study plan in the iCalendar format."""
    with Session(engine) as session:
        student = get_current_student(request, session)
        events = session.exec(select(PlanEvent).where(PlanEvent.student_id == student.id, PlanEvent.status != "superseded").order_by(PlanEvent.start)).all() if student else []
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//RYTHME//Plan d'etudes//FR"]
        for event in events:
            start_value = event.start if event.start.tzinfo else event.start.replace(tzinfo=timezone.utc)
            end_value = event.end if event.end.tzinfo else event.end.replace(tzinfo=timezone.utc)
            start = start_value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            end = end_value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            title = event.title.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
            lines.extend(["BEGIN:VEVENT", f"UID:rythme-{event.id}@local", f"DTSTART:{start}", f"DTEND:{end}", f"SUMMARY:{title}", "END:VEVENT"])
        lines.append("END:VCALENDAR")
        return Response("\r\n".join(lines), media_type="text/calendar", headers={"Content-Disposition": "attachment; filename=rythme-plan.ics"})


@router.post("/plan/valider")
async def validate_plan_proposal(request: Request, proposal_id: int | None = Form(None)):
    with Session(engine) as session:
        student = get_current_student(request, session)
        if not student:
            return RedirectResponse("/connexion", status_code=303)
        query = select(Proposal).where(Proposal.student_id == student.id, Proposal.kind == "plan", Proposal.status == "pending").order_by(Proposal.created_at.desc())
        proposals = session.exec(query).all()
        proposal = next((item for item in proposals if item.id == proposal_id), None) if proposal_id else next((item for item in proposals if item.payload.get("events")), None)
        if not proposal or not proposal.payload.get("events"):
            raise HTTPException(status_code=404, detail="Proposition de planning introuvable.")
        events = proposal.payload["events"]
        try:
            validate_plan(events)
        except RestRuleViolation as error:
            raise HTTPException(status_code=422, detail=error.violations) from error
        week_start = date.fromisoformat(proposal.payload["week_start"])
        week_end = week_start + timedelta(days=7)
        existing = session.exec(select(PlanEvent).where(PlanEvent.student_id == student.id, PlanEvent.start >= datetime.combine(week_start, time.min, tzinfo=timezone.utc), PlanEvent.start < datetime.combine(week_end, time.min, tzinfo=timezone.utc))).all()
        for event in existing:
            event.status = "superseded"
            session.add(event)
        for event in events:
            start = datetime.fromisoformat(event["start"])
            end = datetime.fromisoformat(event["end"])
            session.add(PlanEvent(student_id=student.id, type=event["type"], title=event["title"], start=start, end=end, module_id=event.get("module_id"), status="accepted" if event["type"] != "rest" else "rest"))
        proposal.status = "accepted"
        session.add(proposal)
        versions = session.exec(select(PlanVersion).where(PlanVersion.student_id == student.id).order_by(PlanVersion.version)).all()
        draft = next((item for item in reversed(versions) if item.status == "draft"), None)
        if draft:
            draft.status = "accepted"
            session.add(draft)
        else:
            next_version = max((item.version for item in versions), default=0) + 1
            session.add(PlanVersion(student_id=student.id, version=next_version, status="accepted"))
        session.commit()
        return RedirectResponse("/plan", status_code=303)


@router.get("/plan/imprevu", response_class=HTMLResponse)
async def plan_incident_page(request: Request) -> HTMLResponse:
    """Serve weekly plan with incident chat drawer pre-opened."""
    return render_page(request, "pages/plan.html", {"drawer_open": True})
