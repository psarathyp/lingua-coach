import os
from collections.abc import Iterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from openai import OpenAI, OpenAIError
from pydantic import BaseModel

from sqlmodel import Session, create_engine, func, select
from curriculum import load_curriculum
from mastery import record_attempt
from models import (
    AttemptCreate,
    AttemptResult,
    Card,
    CardCreate,
    Concept,
    ConceptDetail,
    ConceptMastery,
    ConceptRead,
    Language,
    Learner,
    LearnerLevel,
    LearnerProfile,
    MasteryRead,
)

load_dotenv()  # reads backend/.env into environment variables

# ---------- Database ----------

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///lingua.db")
# SQLite needs one extra setting to work with FastAPI's threads; Postgres doesn't.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)


STARTER_CARDS = [
    CardCreate(word="bonjour", meaning="hello", example="Bonjour, comment ça va ?"),
    CardCreate(word="merci", meaning="thank you", example="Merci beaucoup !"),
    CardCreate(word="le livre", meaning="the book", example="J'aime ce livre."),
    CardCreate(word="manger", meaning="to eat", example="Nous mangeons à midi."),
    CardCreate(word="la gare", meaning="the train station", example="La gare est près d’ici."),
]


def add_starter_cards(session: Session) -> None:
    """Fill an empty database with a few cards so the app has something to show."""
    if session.exec(select(Card)).first() is None:
        for starter in STARTER_CARDS:
            session.add(Card.model_validate(starter))
        session.commit()

SKILLS = ["reading", "listening", "writing", "speaking"]


def ensure_default_learner(session: Session) -> None:
    """Until there are accounts, the app has one learner, learning French, at A1."""
    if session.exec(select(Learner)).first() is not None:
        return
    french = session.exec(select(Language).where(Language.code == "fr")).one()
    learner = Learner(name=os.getenv("LEARNER_NAME", "Learner"), language_id=french.id)
    session.add(learner)
    session.flush()
    for skill in SKILLS:
        session.add(LearnerLevel(learner_id=learner.id, skill=skill, level="A1"))
    session.commit()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts. Tables are created by Alembic migrations.
    with Session(engine) as session:
        add_starter_cards(session)
        load_curriculum(session)
        ensure_default_learner(session)
    yield


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def get_current_learner(session: SessionDep) -> Learner:
    # For now there's only one learner. When accounts arrive, this is the one
    # function that changes: it will read the logged-in user from the request.
    learner = session.exec(select(Learner).order_by(Learner.id)).first()
    if learner is None:
        raise HTTPException(status_code=500, detail="No learner found.")
    return learner


LearnerDep = Annotated[Learner, Depends(get_current_learner)]


app = FastAPI(title="Lingua Coach API", lifespan=lifespan)

client = OpenAI()  # picks up OPENAI_API_KEY from the environment
MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")


# ---------- Chat and feedback models ----------


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    language: str
    messages: list[ChatMessage]


class ChatResponse(BaseModel):
    reply: str


class Mistake(BaseModel):
    original: str
    correction: str
    explanation: str


class Feedback(BaseModel):
    is_correct: bool
    corrected: str
    mistakes: list[Mistake]


class FeedbackRequest(BaseModel):
    language: str
    text: str


def tutor_instructions(language: str) -> str:
    return (
        f"You are a friendly conversation partner helping someone practise {language}. "
        f"Always reply in {language}, using simple words and short sentences, "
        "two or three at most. Keep the conversation going by asking a question back. "
        "If the learner makes a mistake, don't lecture: just use the correct form "
        "naturally in your reply."
    )


def feedback_instructions(language: str) -> str:
    return (
        f"You are a {language} teacher checking one sentence written by a learner. "
        "Correct real mistakes only: grammar, spelling, accents, and wrong word choice. "
        "Ignore a missing capital letter or final full stop, since this is a chat. "
        "If the text is already correct, set is_correct to true, copy the text into "
        "corrected unchanged, and leave mistakes empty. "
        "For each mistake, give the wrong part as written, the corrected part, and a "
        "one-sentence explanation in English that a beginner can follow."
    )


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/cards")
def get_cards(session: SessionDep) -> list[Card]:
    return list(session.exec(select(Card).order_by(Card.id)))


@app.post("/api/chat")
def chat(request: ChatRequest) -> ChatResponse:
    if not request.messages:
        raise HTTPException(status_code=400, detail="Send at least one message.")

    try:
        response = client.responses.create(
            model=MODEL,
            instructions=tutor_instructions(request.language),
            input=[m.model_dump() for m in request.messages],
        )
    except OpenAIError as err:
        raise HTTPException(status_code=502, detail=f"AI service error: {err}")

    return ChatResponse(reply=response.output_text)


@app.post("/api/feedback")
def feedback(request: FeedbackRequest) -> Feedback:
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Send some text to check.")

    try:
        response = client.responses.parse(
            model=MODEL,
            instructions=feedback_instructions(request.language),
            input=text,
            text_format=Feedback,
        )
    except OpenAIError as err:
        raise HTTPException(status_code=502, detail=f"AI service error: {err}")

    if response.output_parsed is None:
        raise HTTPException(status_code=502, detail="The AI didn't return any feedback.")

    return response.output_parsed


@app.post("/api/cards", status_code=201)
def add_card(card: CardCreate, session: SessionDep) -> Card:
    word = card.word.strip()
    if not word:
        raise HTTPException(status_code=400, detail="A card needs a word.")

    existing = session.exec(select(Card).where(func.lower(Card.word) == word.lower())).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"'{word}' is already in your flashcards.")

    new_card = Card(word=word, meaning=card.meaning.strip(), example=card.example.strip())
    session.add(new_card)
    session.commit()
    session.refresh(new_card)  # reload it so it has the id the database gave it
    return new_card



# ---------- Curriculum ----------


@app.get("/api/languages")
def list_languages(session: SessionDep) -> list[Language]:
    return list(session.exec(select(Language).order_by(Language.name)))


@app.get("/api/languages/{code}/concepts")
def list_concepts(code: str, session: SessionDep, level: str | None = None) -> list[ConceptRead]:
    language = session.exec(select(Language).where(Language.code == code)).first()
    if language is None:
        raise HTTPException(status_code=404, detail=f"No curriculum for language '{code}'.")

    query = select(Concept).where(Concept.language_id == language.id)
    if level:
        query = query.where(Concept.level == level.upper())
    # "A1" < "A2" < "B1" < ... sorts correctly as text, then file order within a level.
    query = query.order_by(Concept.level, Concept.position)
    return list(session.exec(query))


@app.get("/api/concepts/{concept_id}")
def get_concept(concept_id: int, session: SessionDep) -> ConceptDetail:
    concept = session.get(Concept, concept_id)
    if concept is None:
        raise HTTPException(status_code=404, detail="Concept not found.")
    return ConceptDetail.model_validate(concept, from_attributes=True)



# ---------- Learner profile ----------


@app.get("/api/learner")
def get_learner(learner: LearnerDep, session: SessionDep) -> LearnerProfile:
    language = session.get(Language, learner.language_id)
    levels = session.exec(select(LearnerLevel).where(LearnerLevel.learner_id == learner.id))
    rows = session.exec(
        select(ConceptMastery, Concept)
        .join(Concept, Concept.id == ConceptMastery.concept_id)
        .where(ConceptMastery.learner_id == learner.id)
        .order_by(Concept.level, Concept.position)
    )
    return LearnerProfile(
        id=learner.id,
        name=learner.name,
        language=language.name,
        levels={row.skill: row.level for row in levels},
        mastery=[
            MasteryRead(
                concept_id=concept.id,
                slug=concept.slug,
                name=concept.name,
                level=concept.level,
                mastery=round(m.mastery, 3),
                attempt_count=m.attempt_count,
            )
            for m, concept in rows
        ],
    )


@app.post("/api/attempts", status_code=201)
def create_attempt(data: AttemptCreate, learner: LearnerDep, session: SessionDep) -> AttemptResult:
    if session.get(Concept, data.concept_id) is None:
        raise HTTPException(status_code=404, detail="Concept not found.")

    attempt, previous, row = record_attempt(session, learner.id, data)
    return AttemptResult(
        attempt_id=attempt.id,
        concept_id=data.concept_id,
        previous_mastery=round(previous, 3),
        mastery=round(row.mastery, 3),
    )