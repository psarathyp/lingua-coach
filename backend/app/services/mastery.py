"""Track how well a learner knows each concept.

Mastery is a number from 0.0 (no evidence) to 1.0 (fully mastered). After each
attempt it moves part of the way towards the attempt's score, so recent work
counts more than old work. This is an exponential moving average; something
smarter (Elo, Bayesian Knowledge Tracing) can replace update_mastery later
without changing anything else.
"""

from sqlmodel import Session, select

from app.models import Attempt, AttemptCreate, ConceptMastery, utc_now

LEARNING_RATE = 0.3  # how far one attempt moves mastery: 0.3 means 30% of the gap


def update_mastery(current: float, score: float, rate: float = LEARNING_RATE) -> float:
    """Move mastery part of the way from its current value towards the new score."""
    if not 0.0 <= score <= 1.0:
        raise ValueError(f"score must be between 0 and 1, got {score}")
    if not 0.0 < rate <= 1.0:
        raise ValueError(f"rate must be above 0 and at most 1, got {rate}")
    return current + rate * (score - current)


def record_attempt(session: Session, learner_id: int, data: AttemptCreate) -> tuple[Attempt, float, ConceptMastery]:
    """Save an attempt and update mastery for its concept.

    Returns the saved attempt, the mastery before it, and the updated mastery row.
    """
    attempt = Attempt(learner_id=learner_id, **data.model_dump())
    session.add(attempt)

    row = session.exec(
        select(ConceptMastery).where(
            ConceptMastery.learner_id == learner_id,
            ConceptMastery.concept_id == data.concept_id,
        )
    ).first()
    if row is None:
        row = ConceptMastery(learner_id=learner_id, concept_id=data.concept_id)
        session.add(row)

    previous = row.mastery
    row.mastery = update_mastery(previous, data.score)
    row.attempt_count += 1
    row.updated_at = utc_now()

    session.commit()
    session.refresh(attempt)
    session.refresh(row)
    return attempt, previous, row
