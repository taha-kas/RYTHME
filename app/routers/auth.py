"""Demo authentication routes."""

import hashlib
import hmac

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from app.db import engine
from app.deps import render_page, sign_student_id
from app.models import Student

router = APIRouter()


def _password_matches(password: str, saved: str) -> bool:
    try:
        salt, digest = saved.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 240_000).hex()
        return hmac.compare_digest(actual, digest)
    except ValueError:
        return False


@router.get("/connexion", response_class=HTMLResponse)
async def login_page(request: Request) -> HTMLResponse:
    return render_page(request, "pages/login.html", {"error": ""}, student_name="RYTHME")


@router.post("/connexion", response_class=HTMLResponse)
async def login(request: Request, email: str = Form(...), password: str = Form(...)):
    with Session(engine) as session:
        student = session.exec(select(Student).where(Student.email == email.strip().lower())).first()
        if student and _password_matches(password, student.password_hash):
            response = RedirectResponse("/tableau-de-bord", status_code=303)
            response.set_cookie("rythme_student", sign_student_id(student.id), httponly=True, samesite="lax")
            return response
    return render_page(request, "pages/login.html", {"error": "Adresse e-mail ou mot de passe incorrect."}, student_name="RYTHME")


@router.get("/connexion/demo")
async def demo_login():
    with Session(engine) as session:
        student = session.exec(select(Student).order_by(Student.id)).first()
        if not student:
            return RedirectResponse("/connexion", status_code=303)
        response = RedirectResponse("/tableau-de-bord", status_code=303)
        response.set_cookie("rythme_student", sign_student_id(student.id), httponly=True, samesite="lax")
        return response


@router.get("/deconnexion")
async def logout():
    response = RedirectResponse("/connexion", status_code=303)
    response.delete_cookie("rythme_student")
    return response
