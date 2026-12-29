"""Role-play conversations in social and work situations.

Scenarios are data in backend/scenarios/scenarios.yaml. Each one sets who the AI
plays, who the learner plays, what the learner is trying to achieve, and the
mode: formal (someone you don't know) or friend (someone close).
"""

from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel

from app.models import Scenario

SCENARIOS_FILE = Path(__file__).resolve().parents[2] / "scenarios" / "scenarios.yaml"

RATING_LABELS = {
    0: "Not yet",
    1: "A start",
    2: "Getting there",
    3: "Good",
    4: "Excellent",
}

MIN_LEARNER_MESSAGES = 3

OPENING_REQUEST = "(Start the conversation now with your first line, in character.)"


class ScenarioFile(BaseModel):
    scenarios: list[Scenario]


@lru_cache
def load_scenarios(path: Path = SCENARIOS_FILE) -> list[Scenario]:
    """Read and check the scenarios file once; later calls reuse the result."""
    data = ScenarioFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    slugs = [s.slug for s in data.scenarios]
    duplicates = {s for s in slugs if slugs.count(s) > 1}
    if duplicates:
        raise ValueError(f"duplicate scenario slugs: {sorted(duplicates)}")
    return data.scenarios


def find_scenario(slug: str) -> Scenario | None:
    return next((s for s in load_scenarios() if s.slug == slug), None)


# ---------- Prompts ----------

MODE_RULES = {
    "formal": (
        "This is someone the learner doesn't know, so the conversation is polite and "
        "formal: use the formal 'you' of the language (vous in French, usted in Spanish, "
        "Sie in German, Lei in Italian) and polite expressions throughout. If the learner "
        "is too familiar, stay polite and keep modelling the formal form in your replies."
    ),
    "friend": (
        "This is a close friend, so speak casually and naturally: use the familiar 'you' "
        "(tu in French and Spanish, du in German, tu in Italian), everyday spoken "
        "expressions and a relaxed tone, the way friends really talk."
    ),
}

PERSUASION_RULES = (
    "You are NOT convinced at the start. Over the conversation, raise at least three "
    "realistic objections, one at a time, that fit your character. Only change your "
    "mind when the learner gives good reasons or answers your objections; you can be "
    "half-convinced along the way. Don't give in too easily, but be fair: if the "
    "arguments are good, admit it."
)


def scenario_instructions(language: str, learner_level: str, scenario: Scenario) -> str:
    lines = [
        f"You are taking part in a role-play in {language} with a language learner whose "
        f"level is {learner_level} (CEFR). Keep your language at about that level.",
        "",
        f"Situation: {scenario.setting}",
        f"You play: {scenario.ai_role}",
        f"The learner plays: {scenario.learner_role}",
        f"The learner's goal: {scenario.goal}",
        "",
        MODE_RULES[scenario.mode],
    ]
    if scenario.persuasion:
        lines += ["", PERSUASION_RULES]
    lines += [
        "",
        "Rules:",
        "- Stay in character the whole time. Never mention that this is an exercise.",
        f"- Always speak {language}, in one to three short sentences per turn.",
        "- React to what the learner actually says and keep the conversation moving.",
        "- Don't correct their grammar; the app shows corrections separately.",
    ]
    return "\n".join(lines)


def assessment_instructions(language: str, scenario: Scenario) -> str:
    goal_scale = (
        "goal_rating: how convincing the learner was (0 = didn't try to persuade, "
        "4 = strong, well-reasoned arguments that answered the objections)"
        if scenario.persuasion
        else "goal_rating: how well the learner achieved the goal (0 = not at all, 4 = fully)"
    )
    register_name = "formal and polite" if scenario.mode == "formal" else "casual, as between friends"
    return (
        f"You are a {language} teacher. Below is a role-play between a learner and a "
        f"partner. Situation: {scenario.setting} The learner's goal: {scenario.goal} "
        f"The right register here is {register_name}.\n\n"
        "Judge ONLY the learner's lines. Give three ratings from 0 to 4:\n"
        f"- {goal_scale}\n"
        "- register_rating: whether the learner used the right register consistently "
        "(formal or familiar 'you', greetings, tone)\n"
        "- language_rating: accuracy and range of the language for their level\n\n"
        "summary: two or three sentences in English to the learner: what worked and "
        "the one thing to improve. better_phrases: up to three of the learner's own "
        "phrases rewritten more naturally, as 'what they said → better version'. "
        "register_slips: each place they were too formal or too familiar, in the same "
        "format; empty if none."
    )
