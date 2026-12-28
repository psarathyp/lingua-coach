import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.models import (
    Attempt,
    ChatMessage,
    Concept,
    Language,
    Learner,
    PracticeConcept,
)
from app.services.practice import (
    concept_tutor_instructions,
    rank_suggestions,
    recent_mistakes,
    transcript,
)


def concept_item(id, level, mastery):
    return PracticeConcept(id=id, slug=f"c{id}", name=f"C{id}", level=level,
                           kind="grammar", mastery=mastery, attempt_count=0)


# ---------- rank_suggestions ----------


def test_suggests_the_weakest_concepts_first():
    items = [concept_item(1, "A1", 0.9), concept_item(2, "A1", 0.2), concept_item(3, "A2", 0.5)]
    assert [c.id for c in rank_suggestions(items, "A2")] == [2, 3, 1]


def test_never_suggests_concepts_above_the_learners_level():
    items = [concept_item(1, "A1", 0.9), concept_item(2, "B1", 0.0)]
    assert [c.id for c in rank_suggestions(items, "A2")] == [1]


def test_on_a_tie_the_higher_level_comes_first():
    items = [concept_item(1, "A1", 0.0), concept_item(2, "A2", 0.0)]
    assert [c.id for c in rank_suggestions(items, "A2")] == [2, 1]


def test_returns_at_most_the_limit():
    items = [concept_item(i, "A1", 0.1 * i) for i in range(1, 6)]
    assert len(rank_suggestions(items, "A1", limit=3)) == 3


# ---------- the prompts ----------


def make_concept():
    return Concept(id=1, language_id=1, slug="passe-compose-etre", level="A2", kind="grammar",
                   name="Passé composé with être", description="Movement verbs use être.",
                   position=0)


def test_tutor_prompt_includes_concept_level_and_mistakes():
    text = concept_tutor_instructions("French", "A2", make_concept(),
                                      examples=["Je suis allé au marché."],
                                      recent_mistakes=["j'ai allé → je suis allé"])
    assert "Passé composé with être" in text
    assert "Movement verbs use être." in text
    assert "A2" in text
    assert "j'ai allé → je suis allé" in text
    assert "Je suis allé au marché." in text


def test_tutor_prompt_leaves_out_the_mistakes_section_when_there_are_none():
    text = concept_tutor_instructions("French", "A2", make_concept(), [], [])
    assert "Mistakes this learner made" not in text


def test_transcript_labels_who_said_what():
    messages = [ChatMessage(role="assistant", content="Salut !"),
                ChatMessage(role="user", content="Bonjour")]
    assert transcript(messages) == "Tutor: Salut !\nLearner: Bonjour"


# ---------- recent_mistakes ----------


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_recent_mistakes_are_newest_first_and_not_repeated(session):
    french = Language(code="fr", name="French")
    session.add(french)
    session.flush()
    concept = Concept(language_id=french.id, slug="x", level="A2", kind="grammar",
                      name="X", description="...", position=0)
    learner = Learner(name="Test", language_id=french.id)
    session.add_all([concept, learner])
    session.flush()

    for errors in [["old mistake"], ["repeated", "middle"], ["repeated", "newest"]]:
        session.add(Attempt(learner_id=learner.id, concept_id=concept.id, exercise_type="chat",
                            skill="writing", score=0.5, errors=errors))
        session.flush()
    session.commit()

    assert recent_mistakes(session, learner.id, concept.id) == [
        "repeated", "newest", "middle", "old mistake"]
    assert recent_mistakes(session, learner.id, concept.id, limit=2) == ["repeated", "newest"]
