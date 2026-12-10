import os
from pathlib import Path
from dotenv import load_dotenv

# Always find backend/.env and backend/brochure.txt reliably
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "dev_webhook_secret")
_vercel_url = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
_default_base_url = f"https://{_vercel_url}" if _vercel_url else "http://127.0.0.1:8000"
BASE_URL = (
    os.getenv("BASE_URL")
    or os.getenv("RENDER_EXTERNAL_URL")
    or _default_base_url
).rstrip("/")

BROCHURE_PATH = BASE_DIR / "brochure.txt"

PLANS = {
    "starter": {"name": "Starter Plan", "price": 999},
    "pro": {"name": "Pro Plan", "price": 2999},
    "enterprise": {"name": "Enterprise Plan", "price": 9999},
}

_raw_db_url = os.getenv(
    "DATABASE_URL",
    "postgresql://closeloop:closeloop_dev@localhost:5432/closeloop",
)
DATABASE_URL = _raw_db_url.replace("postgres://", "postgresql://", 1)

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]