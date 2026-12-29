from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app.database import SessionDep
from app.deps import LearnerDep
from app.models import (
    ChatMessage,
    ChatResponse,
    Language,
    LearnerLevel,
    Scenario,
    ScenarioAssessment,
    ScenarioChatRequest,
    ScenarioList,
    ScenarioResult,
    ScenarioRun,
)
from app.services import scenarios as svc
from app.services.practice import assess_with_llm, reply_with_llm, transcript

router = APIRouter(prefix="/api/scenarios", tags=["conversation scenarios"])


def speaking_level(session, learner) -> str:
    row = session.exec(select(LearnerLevel).where(
        LearnerLevel.learner_id == learner.id, LearnerLevel.skill == "speaking")).first()
    return row.level if row else "A1"


def get_scenario(slug: str) -> Scenario:
    scenario = svc.find_scenario(slug)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return scenario


@router.get("")
def list_scenarios(learner: LearnerDep, session: SessionDep) -> ScenarioList:
    language = session.get(Language, learner.language_id)
    return ScenarioList(language=language.name, level=speaking_level(session, learner),
                        scenarios=svc.load_scenarios())


@router.post("/{slug}/start")
def start(slug: str, learner: LearnerDep, session: SessionDep) -> ChatResponse:
    """The AI's opening line, so the learner doesn't face an empty page."""
    scenario = get_scenario(slug)
    language = session.get(Language, learner.language_id)
    instructions = svc.scenario_instructions(language.name, speaking_level(session, learner), scenario)
    try:
        reply = reply_with_llm(instructions, [ChatMessage(role="user", content=svc.OPENING_REQUEST)])
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))
    return ChatResponse(reply=reply)


@router.post("/{slug}/chat")
def chat(slug: str, request: ScenarioChatRequest, learner: LearnerDep,
         session: SessionDep) -> ChatResponse:
    if not any(m.role == "user" for m in request.messages):
        raise HTTPException(status_code=400, detail="Send at least one message.")
    scenario = get_scenario(slug)
    language = session.get(Language, learner.language_id)
    instructions = svc.scenario_instructions(language.name, speaking_level(session, learner), scenario)
    try:
        reply = reply_with_llm(instructions, request.messages)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))
    return ChatResponse(reply=reply)


@router.post("/{slug}/finish")
def finish(slug: str, request: ScenarioChatRequest, learner: LearnerDep,
           session: SessionDep) -> ScenarioResult:
    scenario = get_scenario(slug)
    if sum(m.role == "user" for m in request.messages) < svc.MIN_LEARNER_MESSAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Send at least {svc.MIN_LEARNER_MESSAGES} messages before finishing, "
                   "so there's enough to score.",
        )
    language = session.get(Language, learner.language_id)
    try:
        assessment: ScenarioAssessment = assess_with_llm(
            svc.assessment_instructions(language.name, scenario),
            transcript(request.messages),
            ScenarioAssessment,
        )
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))

    session.add(ScenarioRun(
        learner_id=learner.id,
        scenario_slug=scenario.slug,
        mode=scenario.mode,
        goal_rating=assessment.goal_rating,
        register_rating=assessment.register_rating,
        language_rating=assessment.language_rating,
    ))
    session.commit()
    return ScenarioResult(**assessment.model_dump())
