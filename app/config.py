"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT_DIR / 'rythme.db'}")
DEMO_NOW = os.getenv("DEMO_NOW", "2026-12-05T09:30")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
