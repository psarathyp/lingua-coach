"""Data the app needs on a fresh database: starter flashcards and a default learner."""

from sqlmodel import Session, select

from app.config import LEARNER_NAME
from app.models import Card, CardCreate, Language, Learner, LearnerLevel

SKILLS = ["reading", "listening", "writing", "speaking"]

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


def ensure_default_learner(session: Session) -> None:
    """Until there are accounts, the app has one learner, learning French, at A1."""
    if session.exec(select(Learner)).first() is not None:
        return
    french = session.exec(select(Language).where(Language.code == "fr")).one()
    learner = Learner(name=LEARNER_NAME, language_id=french.id)
    session.add(learner)
    session.flush()
    for skill in SKILLS:
        session.add(LearnerLevel(learner_id=learner.id, skill=skill, level="A1"))
    session.commit()
