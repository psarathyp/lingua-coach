import pytest
from sqlmodel import Session, SQLModel, create_engine, select

from app.services.mastery import record_attempt, update_mastery
from app.models import AttemptCreate, Concept, ConceptMastery, Language, Learner


# ---------- The maths: update_mastery ----------


def test_first_attempt_moves_part_of_the_way():
    # Starting from 0, a perfect score moves mastery 30% of the way to 1.
    assert update_mastery(0.0, 1.0) == pytest.approx(0.3)


def test_a_wrong_answer_lowers_mastery():
    assert update_mastery(0.8, 0.0) == pytest.approx(0.56)


def test_same_score_as_mastery_changes_nothing():
    assert update_mastery(0.6, 0.6) == pytest.approx(0.6)


def test_five_perfect_attempts_pass_the_80_percent_threshold():
    mastery = 0.0
    for _ in range(4):
        mastery = update_mastery(mastery, 1.0)
    assert mastery < 0.8  # four isn't quite enough...

    mastery = update_mastery(mastery, 1.0)
    assert mastery > 0.8  # ...five is


def test_mastery_never_leaves_0_to_1():
    mastery = 0.0
    for score in [1.0, 1.0, 0.0, 1.0, 0.0, 0.0, 1.0] * 10:
        mastery = update_mastery(mastery, score)
        assert 0.0 <= mastery <= 1.0


@pytest.mark.parametrize("bad_score", [-0.1, 1.5])
def test_scores_outside_0_to_1_are_rejected(bad_score):
    with pytest.raises(ValueError):
        update_mastery(0.5, bad_score)


# ---------- With a database: record_attempt ----------


@pytest.fixture
def session():
    """A fresh, empty in-memory SQLite database for each test."""
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def learner_and_concept(session):
    language = Language(code="fr", name="French")
    session.add(language)
    session.flush()
    concept = Concept(language_id=language.id, slug="passe-compose-etre", level="A2",
                      kind="grammar", name="Passé composé with être", description="...", position=0)
    learner = Learner(name="Test", language_id=language.id)
    session.add_all([concept, learner])
    session.commit()
    return learner, concept


def test_record_attempt_creates_mastery_then_updates_it(session, learner_and_concept):
    learner, concept = learner_and_concept
    attempt = AttemptCreate(concept_id=concept.id, exercise_type="chat", skill="speaking", score=1.0)

    _, previous, row = record_attempt(session, learner.id, attempt)
    assert previous == 0.0
    assert row.mastery == pytest.approx(0.3)
    assert row.attempt_count == 1

    _, previous, row = record_attempt(session, learner.id, attempt)
    assert previous == pytest.approx(0.3)
    assert row.mastery == pytest.approx(0.51)
    assert row.attempt_count == 2

    # Still one mastery row per learner and concept, not one per attempt.
    rows = session.exec(select(ConceptMastery)).all()
    assert len(rows) == 1


def test_record_attempt_keeps_the_errors(session, learner_and_concept):
    learner, concept = learner_and_concept
    data = AttemptCreate(concept_id=concept.id, exercise_type="writing", skill="writing",
                         score=0.4, errors=["j'ai allé → je suis allé"], time_taken_seconds=95)

    attempt, _, _ = record_attempt(session, learner.id, data)
    assert attempt.errors == ["j'ai allé → je suis allé"]
    assert attempt.time_taken_seconds == 95
