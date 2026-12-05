"""FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from app.db import init_db

from app.config import STATIC_DIR
from app.routers import (
    admin,
    auth,
    chat,
    courses,
    internships,
    onboarding,
    plan,
    projects,
    quiz,
)

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="RYTHME", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(auth.router)
app.include_router(onboarding.router)
app.include_router(plan.router)
app.include_router(courses.router)
app.include_router(quiz.router)
app.include_router(projects.router)
app.include_router(internships.router)
app.include_router(chat.router)
app.include_router(admin.router)


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    """Redirect root to the dashboard during scaffold phase."""
    return RedirectResponse(url="/tableau-de-bord", status_code=302)
