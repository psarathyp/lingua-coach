"""TEF Canada oral exam, section A: phoning about an advertisement to get information.

The candidate reads an everyday advertisement (a job, a flat, a club, a course…)
and phones to find out more. The examiner plays the person who answers, knows
the details the advertisement leaves out, and only gives them when asked. The
candidate should ask ten to fifteen questions in about five minutes, politely,
while keeping the conversation natural.
"""

import random

from openai import OpenAIError
from pydantic import ValidationError

from app.llm import MODEL, client
from app.models import ChatMessage, ExamAssessment, ExaminerTurn, ExamSession, GeneratedAd

SECTION_A_SECONDS = 5 * 60
TARGET_QUESTIONS = (10, 15)
MIN_CANDIDATE_MESSAGES = 3
OPENING_REQUEST = "(The phone rings. Pick up and greet the caller, in character.)"

AD_KINDS = {
    "job": "a job offer (part-time or full-time)",
    "housing": "a flat, house or room to rent",
    "leisure": "a sports or leisure club",
    "course": "a course or class (language, cooking, music, computing…)",
    "service": "a service (removals, cleaning, childcare, repairs, delivery…)",
    "trip": "a trip, tour or excursion",
    "volunteering": "a volunteering opportunity",
    "event": "an event (festival, exhibition, fair, concert…)",
}


def time_limit_for(mode: str, type_time_limit: int | None) -> int | None:
    """Speaking is always five minutes, like the exam; typing gets the chosen limit."""
    return SECTION_A_SECONDS if mode == "speak" else type_time_limit


def pick_kind(requested: str | None) -> str:
    return requested if requested in AD_KINDS else random.choice(list(AD_KINDS))


# ---------- Prompts ----------


def ad_instructions(kind: str) -> str:
    return (
        "You write practice material for the TEF Canada oral exam, section A. Write one "
        f"realistic everyday advertisement in French: {AD_KINDS[kind]}, as it might appear "
        "on a website, a notice board or in a local paper, set in Canada or France.\n\n"
        "title: the headline of the ad. body: 50 to 90 words, with the organisation's name "
        "and a phone number, but deliberately leaving out important details (exact prices, "
        "times, dates, conditions, what's included, documents needed, location details, "
        "how to sign up), so that a candidate has to phone to ask about them.\n"
        "examiner_role: in English, who answers the phone and their manner.\n"
        "hidden_facts: 12 to 15 short, precise facts in French that this person knows and "
        "the ad doesn't say, consistent with it: prices and discounts, schedules, dates, "
        "address and access, conditions, what to bring, how to register or pay, etc."
    )


def examiner_instructions(session: ExamSession) -> str:
    facts = "\n".join(f"- {fact}" for fact in session.hidden_facts)
    return (
        "You are a TEF Canada oral examiner doing section A. You play "
        f"{session.examiner_role} at {session.organisation}, answering a phone call from "
        "someone who has read this advertisement:\n\n"
        f"{session.ad_title}\n{session.ad_body}\n\n"
        f"What you know:\n{facts}\n\n"
        "How to answer:\n"
        "- Speak French, politely and formally (vous), in a natural telephone style.\n"
        "- Answer each question in one or two short sentences, using the facts above. If "
        "asked something they don't cover, invent a realistic answer that fits.\n"
        "- Never volunteer information that wasn't asked for: the candidate must ask.\n"
        "- If the caller hesitates or says nothing useful, prompt neutrally, for example "
        "'Avez-vous d'autres questions ?'.\n"
        "- Don't correct their French and don't end the call yourself.\n\n"
        "Also return questions_in_last_message: how many distinct real questions the "
        "caller's latest message asked (0 if it asked none; greetings don't count)."
    )


def assessment_instructions(session: ExamSession) -> str:
    if session.mode == "speak":
        how = ("The candidate SPOKE their lines; they were transcribed automatically. Judge them "
               "as speech: ignore punctuation and capital letters, but do count grammar and "
               "vocabulary mistakes you can see in the transcript.\n\n")
    else:
        how = ("The candidate TYPED their lines, with more time than the real exam's five "
               "minutes. Judge the language as you would speech, and don't reward length alone.\n\n")
    return (
        how
        + "You are a TEF Canada oral examiner marking section A. The candidate read this "
        f"advertisement and phoned {session.organisation} to get information:\n\n"
        f"{session.ad_title}\n{session.ad_body}\n\n"
        "Judge ONLY the candidate's lines in the call below.\n\n"
        "questions_asked: every distinct, relevant question the candidate asked, copied as "
        "they asked it, in order (count two questions in one sentence separately; don't "
        "count repeats).\n"
        "Rate from 0 to 4:\n"
        "- question_variety: different question forms (est-ce que, inversion, question "
        "words like combien, quand, où, comment, quel; indirect questions like 'je "
        "voudrais savoir si…')\n"
        "- politeness: formal register throughout (vous), greeting, saying why they're "
        "calling, thanking and closing the call properly\n"
        "- interaction: natural flow: reacting to answers, follow-up questions, linking "
        "words, not just firing a list of questions\n"
        "- language: accuracy and range of grammar and vocabulary\n"
        "estimated_level: the CEFR level this performance suggests.\n"
        "missed_information: three to five useful things they never asked about.\n"
        "better_questions: up to three of their questions rewritten more naturally, as "
        "'what they asked → better question'.\n"
        "summary: three sentences in English to the candidate: overall, a strength, and "
        "the most useful thing to work on before the exam."
    )


def transcript(messages: list[ChatMessage]) -> str:
    who = {"user": "Candidate", "assistant": "Examiner"}
    return "\n".join(f"{who[m.role]}: {m.content}" for m in messages)


# ---------- Calling the LLM ----------


def _parse(instructions: str, input_value, output_model):
    last_error: Exception | None = None
    for _ in range(2):  # one retry if the answer comes back malformed
        try:
            response = client.responses.parse(
                model=MODEL, instructions=instructions, input=input_value, text_format=output_model,
            )
            if response.output_parsed is not None:
                return response.output_parsed
        except (OpenAIError, ValidationError) as err:
            last_error = err
    raise RuntimeError(f"AI service error: {last_error}")


def write_ad_with_llm(kind: str) -> GeneratedAd:
    return _parse(ad_instructions(kind), "Write the advertisement now.", GeneratedAd)


def examiner_turn_with_llm(session: ExamSession, messages: list[ChatMessage]) -> ExaminerTurn:
    return _parse(examiner_instructions(session), [m.model_dump() for m in messages], ExaminerTurn)


def assess_with_llm(session: ExamSession, messages: list[ChatMessage]) -> ExamAssessment:
    return _parse(assessment_instructions(session), transcript(messages), ExamAssessment)
