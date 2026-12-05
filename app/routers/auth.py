"""Authentication routes."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

router = APIRouter()


@router.get("/connexion")
async def login_page(request: Request) -> RedirectResponse:
    """Placeholder redirect to dashboard until Phase 1 adds login page."""
    return RedirectResponse(url="/tableau-de-bord", status_code=302)
