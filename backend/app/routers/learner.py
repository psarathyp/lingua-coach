from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app.database import SessionDep
from app.deps import LearnerDep
from app.models import (
    AttemptCreate,
    AttemptResult,
    Concept,
    ConceptMastery,
    Language,
    LearnerLevel,
    LearnerProfile,
    MasteryRead,
)
from app.services.mastery import record_attempt

router = APIRouter(prefix="/api", tags=["learner"])


@router.get("/learner")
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


@router.post("/attempts", status_code=201)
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
