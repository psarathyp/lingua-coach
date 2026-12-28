from fastapi import APIRouter, HTTPException

from app.database import SessionDep
from app.deps import LearnerDep
from app.models import AnswerIn, PlacementQuestion, PlacementState, PlacementTest
from app.services.placement import answer_question, start_test

router = APIRouter(prefix="/api/placement", tags=["placement"])


@router.post("", status_code=201)
def start(learner: LearnerDep, session: SessionDep) -> PlacementState:
    try:
        return start_test(session, learner)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))


@router.post("/{test_id}/answer")
def answer(test_id: int, data: AnswerIn, learner: LearnerDep, session: SessionDep) -> PlacementState:
    test = session.get(PlacementTest, test_id)
    if test is None or test.learner_id != learner.id:
        raise HTTPException(status_code=404, detail="Placement test not found.")
    if test.status == "done":
        raise HTTPException(status_code=409, detail="This placement test is already finished.")

    question = session.get(PlacementQuestion, data.question_id)
    if question is None or question.test_id != test.id:
        raise HTTPException(status_code=404, detail="Question not found in this test.")
    if question.chosen_index is not None:
        raise HTTPException(status_code=409, detail="This question was already answered.")

    try:
        return answer_question(session, test, question, data.choice_index)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))
