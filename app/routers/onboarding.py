"""Onboarding, document upload, analysis, and diagnostic routes."""

from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlmodel import Session, select
from starlette.datastructures import UploadFile

from app.config import DEMO_NOW, ROOT_DIR
from app.db import engine
from app.deps import get_current_student, render_page
from app.models import Document, Job, Module, PlanVersion, Proposal, Student
from app.services.analysis import ANALYSIS_STEPS, run_analysis_job
from app.services.documents import ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES, extract_preview, parse_schedule_preview
from app.services.planner import PlanCapacityError, generate_plan

router = APIRouter()


def _onboarding_context(session: Session, student: Student, step: int) -> dict:
    documents = session.exec(select(Document).where(Document.student_id == student.id).order_by(Document.id)).all()
    modules = session.exec(select(Module).where(Module.student_id == student.id).order_by(Module.id)).all()
    return {"student": student, "student_name": student.name, "current_step": step, "documents": documents, "modules": modules}


@router.get("/inscription", include_in_schema=False)
async def onboarding_index(request: Request) -> RedirectResponse:
    with Session(engine) as session:
        student = get_current_student(request, session)
        step = min(5, max(1, (student.onboarding_step + 1) if student else 1))
    return RedirectResponse(url=f"/inscription/{step}", status_code=302)


@router.get("/inscription/{step}", response_class=HTMLResponse)
async def onboarding_page(request: Request, step: int) -> HTMLResponse:
    if step not in range(1, 6):
        raise HTTPException(status_code=404, detail="Étape d’inscription inconnue.")
    with Session(engine) as session:
        student = get_current_student(request, session)
        if not student:
            return RedirectResponse("/connexion", status_code=303)
        context = _onboarding_context(session, student, step)
        template = "pages/onboarding_documents.html" if step == 3 else "pages/onboarding_step.html"
        return render_page(request, template, context, student_name=student.name)


@router.post("/inscription/{step}")
async def save_onboarding_step(
    request: Request,
    step: int,
    background_tasks: BackgroundTasks,
):
    if step not in range(1, 6):
        raise HTTPException(status_code=404, detail="Étape d’inscription inconnue.")
    form = await request.form()
    with Session(engine) as session:
        student = get_current_student(request, session)
        if not student:
            return RedirectResponse("/connexion", status_code=303)
        if step == 1:
            student.name = str(form.get("name", student.name)).strip() or student.name
            student.email = str(form.get("email", student.email)).strip().lower() or student.email
        elif step == 2:
            student.program = str(form.get("program", student.program)).strip() or student.program
            student.school = str(form.get("school", student.school)).strip() or student.school
            student.current_semester = max(1, int(form.get("current_semester", student.current_semester)))
            student.commute_mode = str(form.get("commute_mode", student.commute_mode)).strip()
            student.commute_minutes = max(0, int(form.get("commute_minutes", student.commute_minutes or 0)))
            student.internship_need = {"city": str(form.get("internship_city", "Casablanca")).strip()}
        elif step == 3:
            await _save_document_uploads(form, session, student)
        elif step == 4:
            existing = dict(student.availability or {})
            existing_events = [event for event in existing.get("fixed_events", []) if event.get("type") != "extracurricular"]
            activity_name = str(form.get("extracurricular_name", "")).strip()
            activity_day = str(form.get("extracurricular_weekday", "")).strip()
            activity_start = str(form.get("extracurricular_start", "")).strip()
            activity_end = str(form.get("extracurricular_end", "")).strip()
            extracurricular = {"name": activity_name} if activity_name else {}
            if activity_name and activity_day.isdigit() and activity_start and activity_end and activity_end > activity_start:
                existing_events.append({"weekday": int(activity_day), "title": activity_name, "start": activity_start, "end": activity_end, "type": "extracurricular"})
                extracurricular.update({"weekday": int(activity_day), "start": activity_start, "end": activity_end})
            student.extracurricular = extracurricular
            existing.update({
                "weekdays": form.getlist("weekdays") or ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"],
                "study_start": str(form.get("study_start", existing.get("study_start", "08:00"))),
                "study_end": str(form.get("study_end", existing.get("study_end", "21:00"))),
                "sunday_rest": True,
                "weekly_study_hours": max(1, min(30, int(form.get("weekly_study_hours", 8)))),
                "fixed_events": existing_events,
            })
            student.availability = existing
        student.onboarding_step = max(student.onboarding_step, step)
        session.add(student)
        if step < 5:
            session.commit()
            return RedirectResponse(f"/inscription/{step + 1}", status_code=303)

        job = Job(
            student_id=student.id,
            kind="onboarding_analysis",
            status="pending",
            steps=[{"label": label, "status": "pending"} for label in ANALYSIS_STEPS],
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        background_tasks.add_task(run_analysis_job, job.id, student.id)
        return RedirectResponse(f"/analyse?job_id={job.id}", status_code=303)


async def _save_document_uploads(form, session: Session, student: Student) -> None:
    fields = (("schedule_file", "schedule"), ("curriculum_file", "curriculum"))
    uploads = [(form.get(field), kind) for field, kind in fields]
    uploads.extend((upload, "course") for upload in form.getlist("course_files"))
    for upload, kind in uploads:
        if not isinstance(upload, UploadFile) or not upload.filename:
            continue
        extension = Path(upload.filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="Format accepté : PDF, Word, PNG ou JPG.")
        content = await upload.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Chaque fichier doit faire 15 Mo maximum.")
        stored_name = f"{uuid4().hex}{extension}"
        student_dir = ROOT_DIR / "uploads" / str(student.id)
        student_dir.mkdir(parents=True, exist_ok=True)
        (student_dir / stored_name).write_bytes(content)
        preview = extract_preview(content, extension)
        if kind == "schedule":
            parsed_events = parse_schedule_preview(preview)
            if parsed_events:
                student.availability = {**(student.availability or {}), "fixed_events": parsed_events}
                session.add(student)
        document = Document(
            student_id=student.id,
            kind=kind,
            path=f"uploads/{student.id}/{stored_name}",
            status="ready" if preview else "stored",
            extracted={"filename": Path(upload.filename).name, "preview": preview},
        )
        session.add(document)


@router.post("/inscription/3/module")
async def add_onboarding_module(request: Request):
    form = await request.form()
    name = str(form.get("name", "")).strip()
    if not name:
        raise HTTPException(status_code=400, detail="Saisis le nom du module.")
    with Session(engine) as session:
        student = get_current_student(request, session)
        if student:
            existing = session.exec(select(Module).where(Module.student_id == student.id)).all()
            if not any(module.name.casefold() == name.casefold() for module in existing):
                session.add(Module(student_id=student.id, name=name, semester=student.current_semester, origin="school", priority=2, progress=0))
                session.commit()
    return RedirectResponse("/inscription/3", status_code=303)


@router.get("/analyse", response_class=HTMLResponse)
async def analysis_page(request: Request, job_id: int) -> HTMLResponse:
    with Session(engine) as session:
        student = get_current_student(request, session)
        job = session.get(Job, job_id)
        if not job or not student or job.student_id != student.id:
            raise HTTPException(status_code=404, detail="Analyse introuvable.")
        return render_page(request, "pages/analysis.html", {"job": job}, student_name=student.name)


@router.get("/api/jobs/{job_id}")
async def analysis_job_status(request: Request, job_id: int) -> JSONResponse:
    with Session(engine) as session:
        student = get_current_student(request, session)
        job = session.get(Job, job_id)
        if not job or not student or job.student_id != student.id:
            raise HTTPException(status_code=404, detail="Analyse introuvable.")
        proposal_id = next((item.get("proposal_id") for item in job.steps if item.get("proposal_id")), None)
        return JSONResponse({"id": job.id, "status": job.status, "steps": job.steps, "proposal_id": proposal_id})


@router.get("/diagnostic", response_class=HTMLResponse)
async def diagnostic_page(request: Request) -> HTMLResponse:
    with Session(engine) as session:
        student = get_current_student(request, session)
        proposal = session.exec(
            select(Proposal).where(Proposal.student_id == student.id, Proposal.kind == "diagnostic", Proposal.status == "pending").order_by(Proposal.created_at.desc())
        ).first() if student else None
        if not proposal:
            return RedirectResponse("/inscription/5", status_code=303)
        return render_page(request, "pages/diagnostic.html", {"proposal": proposal, "modules": proposal.payload.get("modules", [])}, student_name=student.name)


@router.post("/diagnostic/valider")
async def validate_diagnostic(request: Request):
    form = await request.form()
    with Session(engine) as session:
        student = get_current_student(request, session)
        proposal = session.exec(
            select(Proposal).where(Proposal.student_id == student.id, Proposal.kind == "diagnostic", Proposal.status == "pending").order_by(Proposal.created_at.desc())
        ).first() if student else None
        if not proposal:
            raise HTTPException(status_code=404, detail="Diagnostic en attente introuvable.")
        rows = proposal.payload.get("modules", [])
        requests = []
        for row in rows:
            module_id = int(row["module_id"])
            decision = str(form.get(f"decision_{module_id}", "keep"))
            category = str(form.get(f"category_{module_id}", row["category"])) if decision == "modify" else row["category"]
            if category not in {"late", "useful", "light"}:
                category = row["category"]
            row["category"] = category
            module = session.get(Module, module_id)
            if not module or module.student_id != student.id:
                continue
            hours = float(row["hours"][category])
            requests.append({
                "module_id": module.id,
                "title": module.name,
                "hours": hours,
                "priority": module.priority,
                "semester": module.semester,
                "type": "self_study" if category == "late" else "review",
            })

        weekly_budget = float((student.availability or {}).get("weekly_study_hours", sum(item["hours"] for item in requests)))
        for item in requests:
            allocated = min(item["hours"], weekly_budget)
            item["hours"] = round(allocated * 2) / 2
            weekly_budget = max(0.0, weekly_budget - item["hours"])
        requests = [item for item in requests if item["hours"] > 0]

        demo_date = datetime.fromisoformat(DEMO_NOW).date()
        week_start = demo_date + timedelta(days=7 - demo_date.weekday())
        fixed_events = list((student.availability or {}).get("fixed_events", []))
        try:
            planning_availability = {**(student.availability or {}), "commute_minutes": student.commute_minutes}
            planned = generate_plan(week_start, fixed_events, requests, planning_availability)
        except (PlanCapacityError, ValueError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

        proposal.payload = {
            "modules": rows,
            "week_start": week_start.isoformat(),
            "events": [
                {**event, "start": event["start"].isoformat(), "end": event["end"].isoformat()}
                for event in planned
            ],
        }
        proposal.status = "accepted"
        session.add(proposal)
        version_number = max((item.version for item in session.exec(select(PlanVersion).where(PlanVersion.student_id == student.id)).all()), default=0) + 1
        session.add(Proposal(student_id=student.id, kind="plan", payload={"title": "Ton plan de la semaine prochaine est prêt", "reason": "Il respecte tes disponibilités et les temps de repos.", "week_start": week_start.isoformat(), "events": proposal.payload["events"], "source_diagnostic": proposal.id}, status="pending"))
        session.add(PlanVersion(student_id=student.id, version=version_number, status="draft"))
        session.commit()
        return RedirectResponse("/plan", status_code=303)
