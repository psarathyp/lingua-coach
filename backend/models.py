from datetime import datetime, timezone

from sqlalchemy import DateTime, func
from sqlmodel import Field, SQLModel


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