"""Concept-based practice chats.

Each chat targets one concept. The tutor's system prompt is built from the
concept, the learner's level and their recent mistakes with that concept. When
the learner finishes, a separate call rates how well they used the concept,
and that rating is recorded as an attempt, so it feeds mastery.
"""

from collections.abc import Callable

from openai import OpenAIError
from sqlmodel import Session, select

from app.llm import MODEL, client
from app.models import Attempt, ChatMessage, Concept, PracticeConcept, UsageAssessment
from app.services.placement import LEVELS

RATING_LABELS = {
    0: "Not used yet",
    1: "Tried, with big mistakes",
    2: "Partly right",
    3: "Mostly right",
    4: "Right and natural",
}

MIN_LEARNER_MESSAGES = 3  # too short a chat gives too little evidence to score


# ---------- Choosing what to practise (no database, easy to test) ----------


def rank_suggestions(concepts: list[PracticeConcept], learner_level: str,
                     limit: int = 3) -> list[PracticeConcept]:
    """The weakest concepts at or below the learner's level.

    Lowest mastery first; when two are equal, the one at the higher level (closer
    to where the learner is now) comes first.
    """
    top = LEVELS.index(learner_level)
    in_reach = [c for c in concepts if LEVELS.index(c.level) <= top]
    in_reach.sort(key=lambda c: (c.mastery, -LEVELS.index(c.level)))
    return in_reach[:limit]


# ---------- Building the prompts ----------


def concept_tutor_instructions(language: str, learner_level: str, concept: Concept,
                               examples: list[str], recent_mistakes: list[str]) -> str:
    lines = [
        f"You are a friendly {language} conversation partner. The learner's level is "
        f"{learner_level} (CEFR), so keep your language at about that level.",
        "",
        f"This conversation practises one concept: {concept.name} (CEFR {concept.level}).",
        f"What it covers: {concept.description}",
    ]
    if examples:
        lines.append("Examples of it in use: " + " | ".join(examples))
    if recent_mistakes:
        lines += [
            "",
            "Mistakes this learner made with it recently (watch for these):",
            *[f"- {m}" for m in recent_mistakes],
        ]
    lines += [
        "",
        "How to run the conversation:",
        f"- Always reply in {language}, in two or three short sentences.",
        "- Use the concept naturally yourself in most replies, so the learner hears it.",
        "- Ask questions that make the learner need the concept to answer.",
        "- If they get it wrong, don't lecture: reply using the correct form, "
        "and only explain briefly if they make the same mistake again.",
        "- Keep it a real conversation about something, not a grammar drill.",
    ]
    return "\n".join(lines)


def assessment_instructions(language: str, concept: Concept) -> str:
    return (
        f"You are a {language} teacher. Below is a practice conversation between a "
        f"learner and a tutor. It practised this concept: {concept.name} "
        f"(CEFR {concept.level}): {concept.description}\n\n"
        "Judge ONLY the learner's messages, and only on this concept. Rate them:\n"
        "0 = never tried to use the concept\n"
        "1 = tried, but with major errors every time\n"
        "2 = some correct uses, but frequent errors\n"
        "3 = mostly correct, with minor slips\n"
        "4 = used correctly and naturally throughout\n\n"
        "In evidence, copy the learner's own sentences that used the concept, word "
        "for word. In mistakes, list each error with the concept as "
        "'what they wrote → correct form'. The summary is two short sentences in "
        "English, speaking to the learner: what went well and what to work on."
    )


def transcript(messages: list[ChatMessage]) -> str:
    who = {"user": "Learner", "assistant": "Tutor"}
    return "\n".join(f"{who[m.role]}: {m.content}" for m in messages)


# ---------- Talking to the database ----------


def recent_mistakes(session: Session, learner_id: int, concept_id: int, limit: int = 5) -> list[str]:
    """The learner's latest distinct mistakes with this concept, newest first."""
    attempts = session.exec(
        select(Attempt)
        .where(Attempt.learner_id == learner_id, Attempt.concept_id == concept_id)
        .order_by(Attempt.created_at.desc(), Attempt.id.desc())
        .limit(20)
    )
    found: list[str] = []
    for attempt in attempts:
        for error in attempt.errors:
            if error not in found:
                found.append(error)
            if len(found) == limit:
                return found
    return found


# ---------- Calling the LLM (swapped for fakes in tests) ----------

Replier = Callable[[str, list[ChatMessage]], str]
Assessor = Callable[[str, str], UsageAssessment]


def reply_with_llm(instructions: str, messages: list[ChatMessage]) -> str:
    try:
        response = client.responses.create(
            model=MODEL,
            instructions=instructions,
            input=[m.model_dump() for m in messages],
        )
    except OpenAIError as err:
        raise RuntimeError(f"AI service error: {err}") from err
    return response.output_text


def assess_with_llm(instructions: str, conversation: str, output_model=UsageAssessment):
    """Score a conversation; output_model is the structured shape to return."""
    try:
        response = client.responses.parse(
            model=MODEL,
            instructions=instructions,
            input=conversation,
            text_format=output_model,
        )
    except OpenAIError as err:
        raise RuntimeError(f"AI service error: {err}") from err
    if response.output_parsed is None:
        raise RuntimeError("The AI didn't return a score.")
    return response.output_parsed
