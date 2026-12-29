import pytest
from pydantic import ValidationError

from app.models import ExerciseSet, GeneratedQuestion


def question():
    return GeneratedQuestion(prompt="Je ___ allé.", options=["suis", "ai", "es", "est"],
                             correct_index=0, explanation="Aller takes être.")


def test_an_exercise_set_has_exactly_five_questions():
    assert len(ExerciseSet(questions=[question()] * 5).questions) == 5


@pytest.mark.parametrize("count", [4, 6])
def test_any_other_number_is_rejected(count):
    with pytest.raises(ValidationError):
        ExerciseSet(questions=[question()] * count)
