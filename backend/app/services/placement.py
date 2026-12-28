"""The placement test: a short multiple-choice quiz that sets the starting level.

How it works: questions start at A1. At each level the learner gets two
questions. Two right and they move up a level; two wrong and the test ends;
one of each and a third question decides. Their level is the highest one they
passed. So a beginner is done after two or three questions, and nobody sees
more than three per level.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass

from openai import OpenAIError
from pydantic import ValidationError
from sqlmodel import Session, select

from app.llm import MODEL, client
from app.models import (
    AnswerFeedback,
    AttemptCreate,
    Concept,
    GeneratedQuestion,
    Language,
    Learner,
    LearnerLevel,
    PlacementQuestion,
    PlacementState,
    PlacementTest,
    QuestionOut,
    utc_now,
)
from app.services.mastery import record_attempt

LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]


# ---------- Deciding what comes next (no database, easy to test) ----------


@dataclass
class Ask:
    level: str  # ask another question at this level


@dataclass
class Done:
    level: str  # the test is over; this is the learner's level


def next_step(answers: list[tuple[str, bool]]) -> Ask | Done:
    """Given the answers so far as (level, was_correct), decide what happens next."""
    passed = "A1"  # even someone who misses everything starts at A1
    for level in LEVELS:
        results = [correct for answer_level, correct in answers if answer_level == level]
        right = results.count(True)
        wrong = results.count(False)
        if right >= 2:
            passed = level
            continue  # passed this level: look at the next one
        if wrong >= 2:
            return Done(passed)
        return Ask(level)  # not decided yet: ask another question here
    return Done("C2")  # passed every level


# ---------- Writing a question with the LLM ----------

QuestionWriter = Callable[[Concept, str], GeneratedQuestion]


def question_instructions(language: str) -> str:
    return (
        f"You write placement test questions for learners of {language}. "
        "Write ONE multiple-choice question that checks whether the learner has "
        "mastered the concept you are given, at its CEFR level. "
        f"The question is usually a {language} sentence with one blank shown as ___, "
        "or a short question about meaning. Give exactly four short, different "
        f"options in {language}, exactly one of them correct, and make the wrong "
        "options mistakes a learner at this level would really make. "
        "Write any instruction and the explanation in English; the explanation "
        "is one sentence saying why the right answer is right."
    )


def write_question_with_llm(concept: Concept, language: str) -> GeneratedQuestion:
    examples = "; ".join(e.text for e in concept.examples[:2])
    concept_text = (
        f"Concept: {concept.name} (CEFR {concept.level}).\n"
        f"What it covers: {concept.description}\n"
        f"Example sentences: {examples}"
    )
    last_error: Exception | None = None
    for _ in range(2):  # one retry if the answer comes back malformed
        try:
            response = client.responses.parse(
                model=MODEL,
                instructions=question_instructions(language),
                input=concept_text,
                text_format=GeneratedQuestion,
            )
            if response.output_parsed is not None:
                return response.output_parsed
        except (OpenAIError, ValidationError) as err:
            last_error = err
    raise RuntimeError(f"Couldn't write a placement question: {last_error}")


# ---------- Running a test ----------


def pick_concept(session: Session, language_id: int, level: str, used: set[int]) -> Concept:
    concepts = list(session.exec(
        select(Concept).where(Concept.language_id == language_id, Concept.level == level)
    ))
    if not concepts:
        raise RuntimeError(f"No {level} concepts in the curriculum.")
    fresh = [c for c in concepts if c.id not in used]
    return random.choice(fresh or concepts)  # reuse concepts only if we run out


def add_question(session: Session, test: PlacementTest, level: str,
                 write_question: QuestionWriter) -> PlacementQuestion:
    asked = session.exec(select(PlacementQuestion).where(PlacementQuestion.test_id == test.id))
    used = {q.concept_id for q in asked}
    concept = pick_concept(session, test.language_id, level, used)
    language = session.get(Language, test.language_id)

    generated = write_question(concept, language.name)
    question = PlacementQuestion(
        test_id=test.id,
        concept_id=concept.id,
        level=level,
        prompt=generated.prompt,
        options=generated.options,
        correct_index=generated.correct_index,
        explanation=generated.explanation,
    )
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


def questions_of(session: Session, test: PlacementTest) -> list[PlacementQuestion]:
    return list(session.exec(
        select(PlacementQuestion)
        .where(PlacementQuestion.test_id == test.id)
        .order_by(PlacementQuestion.id)
    ))


def to_question_out(question: PlacementQuestion, number: int) -> QuestionOut:
    return QuestionOut(id=question.id, number=number, level=question.level,
                       prompt=question.prompt, options=question.options)


def start_test(session: Session, learner: Learner,
               write_question: QuestionWriter = write_question_with_llm) -> PlacementState:
    test = PlacementTest(learner_id=learner.id, language_id=learner.language_id)
    session.add(test)
    session.commit()
    session.refresh(test)

    question = add_question(session, test, LEVELS[0], write_question)
    return PlacementState(test_id=test.id, status="in_progress",
                          question=to_question_out(question, 1))


def answer_question(session: Session, test: PlacementTest, question: PlacementQuestion,
                    choice_index: int,
                    write_question: QuestionWriter = write_question_with_llm) -> PlacementState:
    question.chosen_index = choice_index
    question.is_correct = choice_index == question.correct_index
    session.add(question)
    session.commit()

    # Each answer is real evidence about a concept, so it feeds mastery too.
    record_attempt(session, test.learner_id, AttemptCreate(
        concept_id=question.concept_id,
        exercise_type="placement",
        skill="reading",
        score=1.0 if question.is_correct else 0.0,
        errors=[] if question.is_correct else [question.options[choice_index]],
    ))

    feedback = AnswerFeedback(correct=question.is_correct,
                              correct_index=question.correct_index,
                              explanation=question.explanation)

    asked = questions_of(session, test)
    step = next_step([(q.level, bool(q.is_correct)) for q in asked])

    if isinstance(step, Done):
        finish_test(session, test, step.level)
        return PlacementState(test_id=test.id, status="done", last_answer=feedback,
                              result_level=step.level)

    nxt = add_question(session, test, step.level, write_question)
    return PlacementState(test_id=test.id, status="in_progress", last_answer=feedback,
                          question=to_question_out(nxt, len(asked) + 1))


def finish_test(session: Session, test: PlacementTest, level: str) -> None:
    test.status = "done"
    test.result_level = level
    test.finished_at = utc_now()
    session.add(test)

    # The quiz is multiple choice, so for now it sets every skill to the same
    # level. Listening and speaking checks can refine their levels later.
    for row in session.exec(select(LearnerLevel).where(LearnerLevel.learner_id == test.learner_id)):
        row.level = level
        row.updated_at = utc_now()
        session.add(row)
    session.commit()
