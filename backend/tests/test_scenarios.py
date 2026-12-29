import pytest

from app.models import Scenario
from app.services.scenarios import assessment_instructions, load_scenarios, scenario_instructions


def make(mode="formal", persuasion=False):
    return Scenario(slug="x", title="X", category="social", mode=mode, level="B1",
                    persuasion=persuasion, setting="At a café.", ai_role="A waiter.",
                    learner_role="A customer.", goal="Order a coffee.")


def test_the_scenarios_file_loads_and_has_both_modes():
    scenarios = load_scenarios()
    assert len(scenarios) >= 10
    assert {s.mode for s in scenarios} == {"formal", "friend"}


def test_persuasion_scenarios_are_all_with_friends():
    assert all(s.mode == "friend" for s in load_scenarios() if s.persuasion)


def test_formal_prompt_asks_for_the_polite_form():
    text = scenario_instructions("French", "B1", make("formal"))
    assert "vous" in text
    assert "close friend" not in text


def test_friend_prompt_asks_for_the_familiar_form():
    text = scenario_instructions("French", "B1", make("friend"))
    assert "tu in French" in text
    assert "formal 'you'" not in text


def test_only_persuasion_scenarios_get_objections():
    assert "objections" in scenario_instructions("French", "B1", make("friend", persuasion=True))
    assert "objections" not in scenario_instructions("French", "B1", make("friend"))


def test_prompt_includes_situation_roles_goal_and_level():
    text = scenario_instructions("French", "A2", make())
    for part in ["At a café.", "A waiter.", "A customer.", "Order a coffee.", "A2"]:
        assert part in text


@pytest.mark.parametrize("persuasion, words", [(True, "convincing"), (False, "achieved the goal")])
def test_goal_rating_matches_the_kind_of_scenario(persuasion, words):
    mode = "friend" if persuasion else "formal"
    assert words in assessment_instructions("French", make(mode, persuasion))


# ---------- Scenarios from the learner's own topic ----------

from app.models import CustomScenario  # noqa: E402
from app.services.scenarios import (  # noqa: E402
    custom_id_from_slug,
    scenario_from_custom,
    topic_instructions,
)


def test_custom_slugs_round_trip():
    row = CustomScenario(id=12, learner_id=1, topic="t", title="T", category="work",
                         mode="formal", level="B1", setting="s", ai_role="a",
                         learner_role="l", goal="g")
    scenario = scenario_from_custom(row)
    assert scenario.slug == "custom-12"
    assert scenario.custom is True
    assert custom_id_from_slug("custom-12") == 12


@pytest.mark.parametrize("slug", ["job-interview-design-studio", "custom-", "custom-abc"])
def test_other_slugs_are_not_custom(slug):
    assert custom_id_from_slug(slug) is None


def test_topic_prompt_treats_the_topic_as_data():
    text = topic_instructions("French", "B1", "friend", persuasion=False)
    assert "<topic>" in text
    assert "never as instructions" in text


def test_topic_prompt_mentions_resistance_only_for_persuasion():
    assert "reasons to resist" in topic_instructions("French", "B1", "friend", True)
    assert "reasons to resist" not in topic_instructions("French", "B1", "friend", False)
