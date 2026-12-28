from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.database import SessionDep
from app.models import Card, CardCreate

router = APIRouter(prefix="/api/cards", tags=["flashcards"])


@router.get("")
def get_cards(session: SessionDep) -> list[Card]:
    return list(session.exec(select(Card).order_by(Card.id)))


@router.post("", status_code=201)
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
