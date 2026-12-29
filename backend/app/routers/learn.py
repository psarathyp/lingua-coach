from fastapi import APIRouter, HTTPException

from app.database import SessionDep
from app.deps import LearnerDep
from app.models import (
    AttemptCreate,
    Concept,
    ExerciseResultIn,
    ExerciseResultOut,
    Language,
    Learner,
    LessonExercise,
)
from app.services.learn import write_exercises_with_llm
from app.services.mastery import record_attempt

router = APIRouter(prefix="/api/learn", tags=["learn"])


def concept_for(session, learner: Learner, concept_id: int) -> Concept:
    concept = session.get(Concept, concept_id)
    if concept is None or concept.language_id != learner.language_id:
        raise HTTPException(status_code=404, detail="Concept not found.")
    return concept


@router.post("/concepts/{concept_id}/exercises")
def exercises(concept_id: int, learner: LearnerDep, session: SessionDep) -> list[LessonExercise]:
    concept = concept_for(session, learner, concept_id)
    language = session.get(Language, learner.language_id)
    try:
        written = write_exercises_with_llm(concept, language.name)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))
    return [LessonExercise(**q.model_dump()) for q in written.questions]


@router.post("/concepts/{concept_id}/result")
def result(concept_id: int, data: ExerciseResultIn, learner: LearnerDep,
           session: SessionDep) -> ExerciseResultOut:
    concept = concept_for(session, learner, concept_id)
    if data.correct > data.total:
        raise HTTPException(status_code=400, detail="More correct answers than questions.")
    _, previous, row = record_attempt(session, learner.id, AttemptCreate(
        concept_id=concept.id,
        exercise_type="exercise",
        skill="reading",
        score=data.correct / data.total,
        errors=data.errors,
    ))
    return ExerciseResultOut(previous_mastery=round(previous, 3), mastery=round(row.mastery, 3))
