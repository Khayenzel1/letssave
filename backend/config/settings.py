import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=30)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Neon/Render give postgresql:// - force the psycopg3 driver
    _db_url = os.getenv("DATABASE_URL", "").strip() or "sqlite:///letssave.db"
    # Render's disk is wiped on every restart: a SQLite file there would lose every account.
    if os.getenv("RENDER") and _db_url.startswith("sqlite"):
        raise RuntimeError("DATABASE_URL is not set on Render. Paste the Neon connection string into it.")
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif _db_url.startswith("postgresql://"):
        _db_url = _db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    SQLALCHEMY_DATABASE_URI = _db_url
    # Neon suspends when idle and drops connections: test each one before use
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}

    # Comma-separated list of frontend origins allowed to call the API.
    # "*" is fine for local work; set it to your GitHub Pages origin in production.
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

    # Optional: enables the AI coach and "sort with AI" on the import screen.
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")

    # Optional: turns on "Forgot password?" emails, sent through Brevo.
    BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
    MAIL_FROM = os.getenv("MAIL_FROM", "").strip()
    # Where the link in the email points
    APP_URL = (os.getenv("APP_URL", "").strip()
               or ("https://khayenzel1.github.io/letssave" if os.getenv("RENDER") else "http://localhost:3000")).rstrip("/")

    SWAGGER = {
        "title": "LetsSave API",
        "uiversion": 3,
        "version": "1.0.0",
        "description": "Personal budgeting API: budgets, savings pots, goals, payday plan and M-Pesa import.",
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": "JWT token. Format: **Bearer &lt;token&gt;**",
            }
        },
        "security": [{"Bearer": []}],
    }
