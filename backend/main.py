import os
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAI, OpenAIError
from pydantic import BaseModel

load_dotenv()  # reads backend/.env into environment variables


app = FastAPI(title="Lingua Coach API")

client = OpenAI()  # picks up OPENAI_API_KEY from the environment
MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")

class Card(BaseModel):
    word: str
    meaning: str
    example: str


CARDS = [
    Card(word="bonjour", meaning="hello", example="Bonjour, comment ça va ?"),
    Card(word="merci", meaning="thank you", example="Merci beaucoup !"),
    Card(word="le livre", meaning="the book", example="J'aime ce livre."),
    Card(word="manger", meaning="to eat", example="Nous mangeons à midi."),
    Card(word="la gare", meaning="the train station", example="La gare est près d’ici."),
    Card(word="le chat", meaning="the cat", example="Le chat dort.")
]

# A chat message is limited to learner and tutor turns.
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str

# A chat request contains the language and a list of messages.
class ChatRequest(BaseModel):
    language: str
    messages: list[ChatMessage]

# A chat response contains the tutor's reply.
class ChatResponse(BaseModel):
    reply: str

# The tutor instructions are a prompt that guides the AI's behavior in the chat.
def tutor_instructions(language: str) -> str:
    return (
        f"You are a friendly conversation partner helping someone practise {language}. "
        f"Always reply in {language}, using simple words and short sentences, "
        "two or three at most. Keep the conversation going by asking a question back. "
        "If the learner makes a mistake, don't lecture: just use the correct form "
        "naturally in your reply."
    )


# Health check endpoint.
@app.get("/api/health")
def health():
    return {"status": "ok"}

# Cards endpoint that returns a list of Card objects.
@app.get("/api/cards")
def get_cards() -> list[Card]:
    return CARDS

# Chat endpoint that takes a ChatRequest and returns a ChatResponse.
@app.post("/api/chat")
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