"""Load the curriculum from YAML files into the database.

Each file in backend/curriculum/ describes one language. Loading is safe to run
again and again: languages and concepts are matched by their code and slug, so
editing a file updates the existing rows instead of adding duplicates.
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, field_validator
from sqlmodel import Session, delete, select

from app.models import Concept, ExampleItem, Language

# backend/curriculum/, two folders up from this file (backend/app/services/).
CURRICULUM_DIR = Path(__file__).resolve().parents[2] / "curriculum"

CefrLevel = Literal["A1", "A2", "B1", "B2", "C1", "C2"]
ConceptKind = Literal["grammar", "vocabulary", "function"]


# The expected shape of a YAML file. Pydantic checks every file against this,
# so a typo like "level: B3" stops with a clear error instead of bad data.


class ExampleIn(BaseModel):
    text: str
    translation: str


class ConceptIn(BaseModel):
    slug: str
    level: CefrLevel
    kind: ConceptKind
    name: str
    description: str
    examples: list[ExampleIn]


class CurriculumFile(BaseModel):
    code: str
    name: str
    concepts: list[ConceptIn]

    @field_validator("concepts")
    @classmethod
    def slugs_are_unique(cls, concepts: list[ConceptIn]) -> list[ConceptIn]:
        slugs = [c.slug for c in concepts]
        duplicates = {s for s in slugs if slugs.count(s) > 1}
        if duplicates:
            raise ValueError(f"duplicate concept slugs: {sorted(duplicates)}")
        return concepts


def load_curriculum(session: Session, folder: Path = CURRICULUM_DIR) -> None:
    for path in sorted(folder.glob("*.yaml")):
        data = CurriculumFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))

        language = session.exec(select(Language).where(Language.code == data.code)).first()
        if language is None:
            language = Language(code=data.code, name=data.name)
            session.add(language)
            session.flush()  # sends the INSERT now, so language.id is filled in
        language.name = data.name

        for position, item in enumerate(data.concepts):
            concept = session.exec(
                select(Concept).where(Concept.language_id == language.id, Concept.slug == item.slug)
            ).first()
            if concept is None:
                concept = Concept(language_id=language.id, slug=item.slug, position=position,
                                  level=item.level, kind=item.kind, name=item.name,
                                  description=item.description)
                session.add(concept)
                session.flush()

            concept.level = item.level
            concept.kind = item.kind
            concept.name = item.name
            concept.description = item.description
            concept.position = position

            # Examples have no history attached, so simply replace them.
            session.exec(delete(ExampleItem).where(ExampleItem.concept_id == concept.id))
            for example in item.examples:
                session.add(ExampleItem(concept_id=concept.id, text=example.text,
                                        translation=example.translation))

    session.commit()
