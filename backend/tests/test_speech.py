from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.database import get_session
from app.deps import get_current_learner
from app.llm import client
from app.main import app
from app.models import Language, Learner


@pytest.fixture
def api(monkeypatch):
    """The real API, but with an in-memory database, a test learner and a fake transcriber."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        french = Language(code="fr", name="French")
        session.add(french)
        session.flush()
        learner = Learner(name="Test", language_id=french.id)
        session.add(learner)
        session.commit()
        session.refresh(learner)

        calls = {}

        def fake_create(**kwargs):
            calls.update(kwargs)
            return SimpleNamespace(text="  Bonjour, je appelle pour l'annonce.  ")

        monkeypatch.setattr(client.audio.transcriptions, "create", fake_create)
        app.dependency_overrides[get_session] = lambda: session
        app.dependency_overrides[get_current_learner] = lambda: learner
        # No "with": the app's startup (which needs the real database) doesn't run.
        yield TestClient(app), calls
        app.dependency_overrides.clear()


def test_transcribes_audio_in_the_learners_language(api):
    test_client, calls = api
    response = test_client.post("/api/speech/transcribe",
                                files={"audio": ("speech.webm", b"fake-audio", "audio/webm")})
    assert response.status_code == 200
    assert response.json() == {"text": "Bonjour, je appelle pour l'annonce."}
    assert calls["language"] == "fr"
    assert "sans rien corriger" in calls["prompt"]  # mistakes are kept, not fixed


def test_rejects_files_that_are_not_audio(api):
    test_client, _ = api
    response = test_client.post("/api/speech/transcribe",
                                files={"audio": ("notes.txt", b"hello", "text/plain")})
    assert response.status_code == 415


def test_rejects_an_empty_recording(api):
    test_client, _ = api
    response = test_client.post("/api/speech/transcribe",
                                files={"audio": ("speech.webm", b"", "audio/webm")})
    assert response.status_code == 400
