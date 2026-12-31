"""Lingua Coach API: creates the app and plugs in the routers.

Each group of endpoints lives in app/routers/, the tables and request shapes in
app/models/, and logic that isn't about HTTP in app/services/.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import Session

from app.database import engine
from app.routers import cards, chat, curriculum, exam, learn, learner, placement, practice, scenarios, speech
from app.services.curriculum_loader import load_curriculum
from app.services.seed import add_starter_cards, ensure_default_learner


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts. Tables are created by Alembic migrations.
    with Session(engine) as session:
        add_starter_cards(session)
        load_curriculum(session)
        ensure_default_learner(session)
    yield


app = FastAPI(title="Lingua Coach API", lifespan=lifespan)


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}


app.include_router(cards.router)
app.include_router(chat.router)
app.include_router(curriculum.router)
app.include_router(learner.router)
app.include_router(placement.router)
app.include_router(practice.router)
app.include_router(learn.router)
app.include_router(scenarios.router)
app.include_router(exam.router)
app.include_router(speech.router)
