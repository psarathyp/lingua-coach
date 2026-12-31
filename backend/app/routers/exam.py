from fastapi import APIRouter, HTTPException
from sqlmodel import Session

from app.database import SessionDep
from app.deps import LearnerDep
from app.models import (
    AdOut,
    ChatMessage,
    ExamFinishRequest,
    ExamResult,
    ExamSession,
    ExamStart,
    ExamStartRequest,
    ExamTurnOut,
    ExamTurnRequest,
    Learner,
    utc_now,
)
from app.services import exam as svc

router = APIRouter(prefix="/api/exam", tags=["exam practice"])


def own_session(session: Session, learner: Learner, session_id: int) -> ExamSession:
    exam = session.get(ExamSession, session_id)
    if exam is None or exam.learner_id != learner.id:
        raise HTTPException(status_code=404, detail="Exam practice not found.")
    return exam


@router.post("/section-a", status_code=201)
def start_section_a(request: ExamStartRequest, learner: LearnerDep, session: SessionDep) -> ExamStart:
    kind = svc.pick_kind(request.ad_kind)
    try:
        ad = svc.write_ad_with_llm(kind)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))

    exam = ExamSession(learner_id=learner.id, ad_kind=kind, ad_title=ad.title, ad_body=ad.body,
                       organisation=ad.organisation, examiner_role=ad.examiner_role,
                       hidden_facts=ad.hidden_facts, mode=request.mode,
                       time_limit_seconds=svc.time_limit_for(request.mode, request.type_time_limit))
    session.add(exam)
    session.commit()
    session.refresh(exam)

    try:
        opening = svc.examiner_turn_with_llm(
            exam, [ChatMessage(role="user", content=svc.OPENING_REQUEST)]).reply
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))

    return ExamStart(
        session_id=exam.id,
        ad=AdOut(kind=kind, title=exam.ad_title, body=exam.ad_body, organisation=exam.organisation),
        opening=opening,
        mode=exam.mode,
        time_limit_seconds=exam.time_limit_seconds,
    )


@router.post("/{session_id}/turn")
def turn(session_id: int, request: ExamTurnRequest, learner: LearnerDep,
         session: SessionDep) -> ExamTurnOut:
    exam = own_session(session, learner, session_id)
    if exam.status == "done":
        raise HTTPException(status_code=409, detail="This practice is already finished.")
    if not request.messages or request.messages[-1].role != "user":
        raise HTTPException(status_code=400, detail="The last message must be the candidate's.")
    try:
        result = svc.examiner_turn_with_llm(exam, request.messages)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))
    return ExamTurnOut(reply=result.reply, questions_in_last_message=result.questions_in_last_message)


@router.post("/{session_id}/finish")
def finish(session_id: int, request: ExamFinishRequest, learner: LearnerDep,
           session: SessionDep) -> ExamResult:
    exam = own_session(session, learner, session_id)
    if exam.status == "done":
        raise HTTPException(status_code=409, detail="This practice is already finished.")
    if sum(m.role == "user" for m in request.messages) < svc.MIN_CANDIDATE_MESSAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Ask at least {svc.MIN_CANDIDATE_MESSAGES} things before finishing, "
                   "so there's enough to mark.",
        )
    try:
        assessment = svc.assess_with_llm(exam, request.messages)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))

    exam.status = "done"
    exam.question_count = len(assessment.questions_asked)
    exam.estimated_level = assessment.estimated_level
    exam.seconds_used = request.seconds_used
    exam.finished_at = utc_now()
    session.add(exam)
    session.commit()

    return ExamResult(mode=exam.mode, time_limit_seconds=exam.time_limit_seconds,
                      question_count=exam.question_count, hidden_facts=exam.hidden_facts,
                      **assessment.model_dump())
