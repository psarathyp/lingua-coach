from datetime import datetime, timezone
from typing import Literal

from sqlalchemy import JSON, DateTime, UniqueConstraint, func
from sqlmodel import Field, Relationship, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Card(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    word: str = Field(index=True)
    meaning: str
    example: str

    # Spaced repetition schedule. server_default fills these in for cards
    # that already exist when the columns are added.
    due_at: datetime = Field(
        default_factory=utc_now,
        index=True,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={"server_default": func.now()},
    )
    interval_days: int = Field(default=0, sa_column_kwargs={"server_default": "0"})
    ease: float = Field(default=2.5, sa_column_kwargs={"server_default": "2.5"})
    repetitions: int = Field(default=0, sa_column_kwargs={"server_default": "0"})


class CardCreate(SQLModel):
    word: str
    meaning: str
    example: str




# ---------- Curriculum ----------
# The curriculum is data: it's loaded from YAML files in backend/curriculum/.


class Language(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True)  # "fr", "es", "en"
    name: str  # "French"

    concepts: list["Concept"] = Relationship(back_populates="language")


class Concept(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("language_id", "slug"),)

    id: int | None = Field(default=None, primary_key=True)
    language_id: int = Field(foreign_key="language.id", index=True)
    slug: str  # stable name from the YAML file, e.g. "passe-compose-etre"
    level: str = Field(index=True)  # CEFR: A1, A2, B1, B2, C1, C2
    kind: str  # grammar, vocabulary or function
    name: str
    description: str
    position: int  # order within the file

    language: Language | None = Relationship(back_populates="concepts")
    examples: list["ExampleItem"] = Relationship(back_populates="concept")


class ExampleItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    text: str  # in the language being learned
    translation: str  # in English

    concept: Concept | None = Relationship(back_populates="examples")


# Shapes for API responses (not tables).


class ExampleRead(SQLModel):
    text: str
    translation: str


class ConceptRead(SQLModel):
    id: int
    slug: str
    level: str
    kind: str
    name: str
    description: str


class ConceptDetail(ConceptRead):
    examples: list[ExampleRead]



# ---------- Learner profile ----------


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Learner(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    language_id: int = Field(foreign_key="language.id")  # the language being learned
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={"server_default": func.now()},
    )


class LearnerLevel(SQLModel, table=True):
    """The learner's CEFR level for one skill."""

    __table_args__ = (UniqueConstraint("learner_id", "skill"),)

    id: int | None = Field(default=None, primary_key=True)
    learner_id: int = Field(foreign_key="learner.id", index=True)
    skill: str  # reading, listening, writing or speaking
    level: str  # A1 to C2
    updated_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))


class Attempt(SQLModel, table=True):
    """One exercise the learner did, and how it went."""

    id: int | None = Field(default=None, primary_key=True)
    learner_id: int = Field(foreign_key="learner.id", index=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    exercise_type: str  # chat, reading, listening, writing, placement, flashcard
    skill: str  # reading, listening, writing or speaking
    score: float  # 0.0 to 1.0
    errors: list[str] = Field(default_factory=list, sa_type=JSON)
    time_taken_seconds: int | None = None
    created_at: datetime = Field(
        default_factory=utc_now,
        index=True,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={"server_default": func.now()},
    )


class ConceptMastery(SQLModel, table=True):
    """How well the learner knows one concept, from 0.0 to 1.0."""

    __table_args__ = (UniqueConstraint("learner_id", "concept_id"),)

    id: int | None = Field(default=None, primary_key=True)
    learner_id: int = Field(foreign_key="learner.id", index=True)
    concept_id: int = Field(foreign_key="concept.id", index=True)
    mastery: float = 0.0
    attempt_count: int = 0
    updated_at: datetime = Field(default_factory=utc_now, sa_type=DateTime(timezone=True))


# Shapes for the learner API (not tables).


class AttemptCreate(SQLModel):
    concept_id: int
    exercise_type: Literal["chat", "reading", "listening", "writing", "placement", "flashcard"]
    skill: Literal["reading", "listening", "writing", "speaking"]
    score: float = Field(ge=0.0, le=1.0)
    errors: list[str] = []
    time_taken_seconds: int | None = Field(default=None, ge=0)


class AttemptResult(SQLModel):
    attempt_id: int
    concept_id: int
    previous_mastery: float
    mastery: float


class MasteryRead(SQLModel):
    concept_id: int
    slug: str
    name: str
    level: str
    mastery: float
    attempt_count: int


class LearnerProfile(SQLModel):
    id: int
    name: str
    language: str
    levels: dict[str, str]  # skill -> CEFR level
    mastery: list[MasteryRead]