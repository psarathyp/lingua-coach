import pytest
from sqlmodel import Session, SQLModel, create_engine, select

from app.models import (
    Attempt,
    Concept,
    GeneratedQuestion,
    Language,
    Learner,
    LearnerLevel,
    PlacementQuestion,
    PlacementTest,
)
from app.services.placement import Ask, Done, LEVELS, answer_question, next_step, start_test


# ---------- next_step: the rules, without a database ----------


def test_starts_at_a1():
    assert next_step([]) == Ask("A1")


def test_two_right_moves_up_a_level():
    assert next_step([("A1", True), ("A1", True)]) == Ask("A2")


def test_one_right_one_wrong_asks_a_third_question():
    assert next_step([("A1", True), ("A1", False)]) == Ask("A1")


def test_the_third_question_decides():
    assert next_step([("A1", True), ("A1", False), ("A1", True)]) == Ask("A2")
    assert next_step([("A1", True), ("A1", False), ("A1", False)]) == Done("A1")


def test_level_is_the_highest_one_passed():
    answers = [("A1", True), ("A1", True),
               ("A2", True), ("A2", True),
               ("B1", False), ("B1", False)]
    assert next_step(answers) == Done("A2")


def test_missing_everything_still_places_at_a1():
    assert next_step([("A1", False), ("A1", False)]) == Done("A1")


def test_passing_every_level_places_at_c2():
    answers = [(level, True) for level in LEVELS for _ in range(2)]
    assert next_step(answers) == Done("C2")


# ---------- A whole test, with a database and a fake question writer ----------


def fake_writer(concept: Concept, language: str) -> GeneratedQuestion:
    # The right answer is always option 0, so tests can choose it on purpose.
    return GeneratedQuestion(prompt=f"Question about {concept.slug}",
                             options=["right", "wrong 1", "wrong 2", "wrong 3"],
                             correct_index=0, explanation="Because.")


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def learner(session):
    french = Language(code="fr", name="French")
    session.add(french)
    session.flush()
    for position, level in enumerate(LEVELS):
        session.add(Concept(language_id=french.id, slug=f"concept-{level}", level=level,
                            kind="grammar", name=level, description="...", position=position))
    learner = Learner(name="Test", language_id=french.id)
    session.add(learner)
    session.flush()
    for skill in ["reading", "listening", "writing", "speaking"]:
        session.add(LearnerLevel(learner_id=learner.id, skill=skill, level="A1"))
    session.commit()
    return learner


def answer(session, state, right: bool):
    test = session.get(PlacementTest, state.test_id)
    question = session.get(PlacementQuestion, state.question.id)
    return answer_question(session, test, question, 0 if right else 1, fake_writer)


def test_a_full_placement_test(session, learner):
    state = start_test(session, learner, fake_writer)
    assert state.question.level == "A1"
    assert state.question.number == 1

    # A1: right, right. A2: right, right. B1: wrong, wrong.
    for right in [True, True, True, True, False]:
        state = answer(session, state, right)
        assert state.status == "in_progress"
    state = answer(session, state, False)

    assert state.status == "done"
    assert state.result_level == "A2"
    assert state.last_answer.correct is False
    assert state.last_answer.correct_index == 0

    levels = session.exec(select(LearnerLevel).where(LearnerLevel.learner_id == learner.id))
    assert {row.level for row in levels} == {"A2"}

    attempts = session.exec(select(Attempt)).all()
    assert len(attempts) == 6
    assert all(a.exercise_type == "placement" for a in attempts)


def test_the_answer_is_never_in_the_question_sent_to_the_browser(session, learner):
    state = start_test(session, learner, fake_writer)
    assert "correct_index" not in state.question.model_dump()
