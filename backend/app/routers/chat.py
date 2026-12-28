from fastapi import APIRouter, HTTPException
from openai import OpenAIError

from app.llm import MODEL, client
from app.models import ChatRequest, ChatResponse, Feedback, FeedbackRequest
from app.services.prompts import feedback_instructions, tutor_instructions

router = APIRouter(prefix="/api", tags=["conversation"])


@router.post("/chat")
def chat(request: ChatRequest) -> ChatResponse:
    if not request.messages:
        raise HTTPException(status_code=400, detail="Send at least one message.")

    try:
        response = client.responses.create(
            model=MODEL,
            instructions=tutor_instructions(request.language),
            input=[m.model_dump() for m in request.messages],
        )
    except OpenAIError as err:
        raise HTTPException(status_code=502, detail=f"AI service error: {err}")

    return ChatResponse(reply=response.output_text)


@router.post("/feedback")
def feedback(request: FeedbackRequest) -> Feedback:
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Send some text to check.")

    try:
        response = client.responses.parse(
            model=MODEL,
            instructions=feedback_instructions(request.language),
            input=text,
            text_format=Feedback,
        )
    except OpenAIError as err:
        raise HTTPException(status_code=502, detail=f"AI service error: {err}")

    if response.output_parsed is None:
        raise HTTPException(status_code=502, detail="The AI didn't return any feedback.")

    return response.output_parsed
