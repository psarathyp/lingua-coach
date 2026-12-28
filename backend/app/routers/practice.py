from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select

from app.database import SessionDep
from app.deps import LearnerDep
from app.models import (
    AttemptCreate,
    ChatResponse,
    Concept,
    ConceptMastery,
    Language,
    Learner,
    LearnerLevel,
    PracticeChatRequest,
    PracticeConcept,
    PracticeFinishRequest,
    PracticeOptions,
    PracticeResult,
)
from app.services import practice
from app.services.mastery import record_attempt

router = APIRouter(prefix="/api/practice", tags=["practice"])

PRACTICE_SKILL = "writing"  # the chat is typed for now; speaking comes with voice


def learner_level(session: Session, learner: Learner) -> str:
    row = session.exec(select(LearnerLevel).where(
        LearnerLevel.learner_id == learner.id, LearnerLevel.skill == PRACTICE_SKILL)).first()
    return row.level if row else "A1"


def get_concept_for(session: Session, learner: Learner, concept_id: int) -> Concept:
    concept = session.get(Concept, concept_id)
    if concept is None or concept.language_id != learner.language_id:
        raise HTTPException(status_code=404, detail="Concept not found.")
    return concept


@router.get("/options")
def options(learner: LearnerDep, session: SessionDep) -> PracticeOptions:
    language = session.get(Language, learner.language_id)
    level = learner_level(session, learner)

    mastery = {
        m.concept_id: m
        for m in session.exec(select(ConceptMastery).where(ConceptMastery.learner_id == learner.id))
    }
    concepts = session.exec(
        select(Concept).where(Concept.language_id == learner.language_id)
        .order_by(Concept.level, Concept.position)
    )
    items = [
        PracticeConcept(
            id=c.id, slug=c.slug, name=c.name, level=c.level, kind=c.kind,
            mastery=round(mastery[c.id].mastery, 3) if c.id in mastery else 0.0,
            attempt_count=mastery[c.id].attempt_count if c.id in mastery else 0,
        )
        for c in concepts
    ]
    return PracticeOptions(language=language.name, level=level,
                           suggested=practice.rank_suggestions(items, level), concepts=items)


@router.post("/chat")
def chat(request: PracticeChatRequest, learner: LearnerDep, session: SessionDep) -> ChatResponse:
    if not request.messages:
        raise HTTPException(status_code=400, detail="Send at least one message.")
    concept = get_concept_for(session, learner, request.concept_id)
    language = session.get(Language, learner.language_id)

    instructions = practice.concept_tutor_instructions(
        language=language.name,
        learner_level=learner_level(session, learner),
        concept=concept,
        examples=[e.text for e in concept.examples[:3]],
        recent_mistakes=practice.recent_mistakes(session, learner.id, concept.id),
    )
    try:
        reply = practice.reply_with_llm(instructions, request.messages)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))
    return ChatResponse(reply=reply)


@router.post("/finish")
def finish(request: PracticeFinishRequest, learner: LearnerDep, session: SessionDep) -> PracticeResult:
    concept = get_concept_for(session, learner, request.concept_id)
    learner_turns = [m for m in request.messages if m.role == "user"]
    if len(learner_turns) < practice.MIN_LEARNER_MESSAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Send at least {practice.MIN_LEARNER_MESSAGES} messages before finishing, "
                   "so there's enough to score.",
        )
    language = session.get(Language, learner.language_id)

    try:
        assessment = practice.assess_with_llm(
            practice.assessment_instructions(language.name, concept),
            practice.transcript(request.messages),
        )
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))

    score = assessment.rating / 4
    _, previous, row = record_attempt(session, learner.id, AttemptCreate(
        concept_id=concept.id,
        exercise_type="chat",
        skill=PRACTICE_SKILL,
        score=score,
        errors=assessment.mistakes,
    ))
    return PracticeResult(
        rating=assessment.rating,
        rating_label=practice.RATING_LABELS[assessment.rating],
        score=score,
        summary=assessment.summary,
        evidence=assessment.evidence,
        mistakes=assessment.mistakes,
        previous_mastery=round(previous, 3),
        mastery=round(row.mastery, 3),
    )
