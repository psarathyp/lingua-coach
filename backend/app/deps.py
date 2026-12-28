from typing import Annotated

from fastapi import Depends, HTTPException
from sqlmodel import select

from app.database import SessionDep
from app.models import Learner


def get_current_learner(session: SessionDep) -> Learner:
    # For now there's only one learner. When accounts arrive, this is the one
    # function that changes: it will read the logged-in user from the request.
    learner = session.exec(select(Learner).order_by(Learner.id)).first()
    if learner is None:
        raise HTTPException(status_code=500, detail="No learner found.")
    return learner


LearnerDep = Annotated[Learner, Depends(get_current_learner)]
