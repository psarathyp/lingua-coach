from datetime import datetime, timezone

from sqlalchemy import DateTime, func, UniqueConstraint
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