"""Practice exercises for a concept, written by the LLM from the curriculum."""

from openai import OpenAIError
from pydantic import ValidationError

from app.llm import MODEL, client
from app.models import Concept, ExerciseSet
from app.models.learn import EXERCISES_PER_SET


def exercise_instructions(language: str) -> str:
    return (
        f"You write practice exercises for learners of {language}. For the concept you "
        f"are given, write exactly {EXERCISES_PER_SET} multiple-choice exercises at its "
        "CEFR level. Vary them: some sentences with one blank shown as ___, some asking "
        "which of four sentences is correct, some asking for the right meaning or "
        f"translation. Each has four short, different options in {language} (or in "
        "English for meaning questions), exactly one correct, and wrong options that are "
        "mistakes a learner would really make. Write any instruction and the explanation "
        "in English; the explanation is one sentence saying why the answer is right. "
        "Use everyday situations, and don't repeat the example sentences you're given."
    )


def concept_brief(concept: Concept) -> str:
    examples = "; ".join(e.text for e in concept.examples[:3])
    return (
        f"Concept: {concept.name} (CEFR {concept.level}, {concept.kind}).\n"
        f"What it covers: {concept.description}\n"
        f"Example sentences: {examples}"
    )


def write_exercises_with_llm(concept: Concept, language: str) -> ExerciseSet:
    last_error: Exception | None = None
    for _ in range(2):  # one retry if the answer comes back malformed
        try:
            response = client.responses.parse(
                model=MODEL,
                instructions=exercise_instructions(language),
                input=concept_brief(concept),
                text_format=ExerciseSet,
            )
            if response.output_parsed is not None:
                return response.output_parsed
        except (OpenAIError, ValidationError) as err:
            last_error = err
    raise RuntimeError(f"Couldn't write exercises: {last_error}")
