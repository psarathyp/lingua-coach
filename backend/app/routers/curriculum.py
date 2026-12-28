from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app.database import SessionDep
from app.models import Concept, ConceptDetail, ConceptRead, Language

router = APIRouter(prefix="/api", tags=["curriculum"])


@router.get("/languages")
def list_languages(session: SessionDep) -> list[Language]:
    return list(session.exec(select(Language).order_by(Language.name)))


@router.get("/languages/{code}/concepts")
def list_concepts(code: str, session: SessionDep, level: str | None = None) -> list[ConceptRead]:
    language = session.exec(select(Language).where(Language.code == code)).first()
    if language is None:
        raise HTTPException(status_code=404, detail=f"No curriculum for language '{code}'.")

    query = select(Concept).where(Concept.language_id == language.id)
    if level:
        query = query.where(Concept.level == level.upper())
    # "A1" < "A2" < "B1" < ... sorts correctly as text, then file order within a level.
    query = query.order_by(Concept.level, Concept.position)
    return list(session.exec(query))


@router.get("/concepts/{concept_id}")
def get_concept(concept_id: int, session: SessionDep) -> ConceptDetail:
    concept = session.get(Concept, concept_id)
    if concept is None:
        raise HTTPException(status_code=404, detail="Concept not found.")
    return ConceptDetail.model_validate(concept, from_attributes=True)
