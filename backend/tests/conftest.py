import os
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Point SQLAlchemy at an isolated temp SQLite database before importing app modules
_TEST_DIR = tempfile.mkdtemp(prefix="closeloop_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DIR}/test.db"
os.environ["RAZORPAY_WEBHOOK_SECRET"] = "test_webhook_secret"
os.environ.setdefault("GROQ_API_KEY", "test_groq_key")
os.environ.setdefault("GEMINI_API_KEY", "test_gemini_key")


def _fake_embedding_vector(text: str) -> list[float]:
    lower = text.lower()
    vec = [
        1.0 if "starter" in lower else 0.0,
        1.0 if "pro" in lower else 0.0,
        1.0 if "enterprise" in lower else 0.0,
        1.0 if "refund" in lower else 0.0,
        1.0 if "support" in lower else 0.0,
        1.0 if "plan" in lower else 0.0,
        1.0 if "integration" in lower or "whatsapp" in lower else 0.0,
        1.0 if "security" in lower or "hmac" in lower else 0.0,
    ]
    # Non-zero orthogonal dimension so unrelated queries never divide by zero
    vec.append(1.0 if sum(vec) == 0.0 else 0.0)
    return vec


def _fake_embeddings_create(self, model, input, **kwargs):
    return SimpleNamespace(data=[SimpleNamespace(embedding=_fake_embedding_vector(input))])


# Patch embedding calls before app.services.rag embeds brochure.txt at import time
_embed_patcher = patch(
    "openai.resources.embeddings.Embeddings.create",
    new=_fake_embeddings_create,
)
_embed_patcher.start()

from app.database import Base, Lead, Message, Order, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    yield
    _embed_patcher.stop()
    engine.dispose()
    shutil.rmtree(_TEST_DIR, ignore_errors=True)


@pytest.fixture(autouse=True)
def clean_tables():
    with SessionLocal() as db:
        db.query(Order).delete()
        db.query(Message).delete()
        db.query(Lead).delete()
        db.commit()


@pytest.fixture()
def client():
    return TestClient(app)
