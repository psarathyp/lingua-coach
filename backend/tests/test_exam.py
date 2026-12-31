import pytest
from pydantic import ValidationError

from app.models import ChatMessage, ExaminerTurn, ExamSession
from app.services.exam import (
    AD_KINDS,
    ad_instructions,
    assessment_instructions,
    examiner_instructions,
    pick_kind,
    transcript,
)


def make_session():
    return ExamSession(id=1, learner_id=1, ad_kind="leisure", ad_title="Club de yoga",
                       ad_body="Cours pour tous niveaux. Appelez le 01 23 45 67 89.",
                       organisation="Studio Zen", examiner_role="The receptionist.",
                       hidden_facts=["Le cours coûte 15 € la séance.", "Le studio ouvre à 7 h."])


def test_a_requested_kind_is_kept():
    assert pick_kind("housing") == "housing"


@pytest.mark.parametrize("requested", [None, "nonsense"])
def test_otherwise_a_kind_is_picked_at_random(requested):
    assert pick_kind(requested) in AD_KINDS


def test_ad_prompt_asks_to_leave_details_out():
    assert "deliberately leaving out" in ad_instructions("job")


def test_examiner_knows_the_hidden_facts_and_waits_to_be_asked():
    text = examiner_instructions(make_session())
    assert "Le cours coûte 15 € la séance." in text
    assert "Never volunteer" in text
    assert "vous" in text


def test_marking_prompt_includes_the_ad():
    assert "Club de yoga" in assessment_instructions(make_session())


def test_transcript_uses_exam_roles():
    messages = [ChatMessage(role="assistant", content="Allô ?"),
                ChatMessage(role="user", content="Bonjour !")]
    assert transcript(messages) == "Examiner: Allô ?\nCandidate: Bonjour !"


def test_question_count_cannot_be_negative():
    with pytest.raises(ValidationError):
        ExaminerTurn(reply="Oui.", questions_in_last_message=-1)
