from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel

from app.database import SessionDep
from app.deps import LearnerDep
from app.models import Language
from app.services.speech import MAX_AUDIO_BYTES, transcribe

router = APIRouter(prefix="/api/speech", tags=["speech"])


class Transcript(BaseModel):
    text: str


@router.post("/transcribe")
async def transcribe_audio(audio: UploadFile, learner: LearnerDep, session: SessionDep) -> Transcript:
    content_type = (audio.content_type or "").split(";")[0]
    if not (content_type.startswith("audio/") or content_type == "video/webm"):
        raise HTTPException(status_code=415, detail="Please send an audio recording.")

    data = await audio.read(MAX_AUDIO_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail="The recording is empty.")
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="That recording is too long. Keep each answer short.")

    language = session.get(Language, learner.language_id)
    try:
        text = transcribe(data, audio.filename or "speech.webm", content_type, language.code)
    except RuntimeError as err:
        raise HTTPException(status_code=502, detail=str(err))
    if not text:
        raise HTTPException(status_code=422, detail="I didn't catch that. Try again, a little closer to the microphone.")
    return Transcript(text=text)
