import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    """Application configuration loaded from environment variables."""

    IS_VERCEL = bool(os.environ.get("VERCEL"))
    RUNTIME_DIR = "/tmp/careercompass" if IS_VERCEL else BASE_DIR

    SECRET_KEY = os.environ.get("SECRET_KEY", "careercompass-local-dev-key")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(RUNTIME_DIR, "database", "careercompass.db")
    )
    SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")

    UPLOAD_FOLDER = os.path.join(RUNTIME_DIR, "uploads")
    GENERATED_RESUMES_FOLDER = os.path.join(RUNTIME_DIR, "generated_resumes")
    GENERATED_REPORTS_FOLDER = os.path.join(RUNTIME_DIR, "generated_resumes", "reports")

    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB upload limit
    ALLOWED_EXTENSIONS = {"pdf", "txt", "json", "png", "jpg", "jpeg"}

    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()
    PORT = int(os.environ.get("PORT", 5000))
