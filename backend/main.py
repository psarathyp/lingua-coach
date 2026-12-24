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

# A mistake contains the original text, the correction, and an explanation.
class Mistake(BaseModel):
    original: str
    correction: str
    explanation: str

# Feedback contains information about the correctness of a response and any corrections.
class Feedback(BaseModel):
    is_correct: bool
    corrected: str
    mistakes: list[Mistake]

# A feedback request contains the language and the text to be evaluated.
class FeedbackRequest(BaseModel):
    language: str
    text: str

# The tutor instructions are a prompt that guides the AI's behavior in the chat.
def tutor_instructions(language: str) -> str:
    return (
        f"You are a friendly conversation partner helping someone practise {language}. "
        f"Always reply in {language}, using simple words and short sentences, "
        "two or three at most. Keep the conversation going by asking a question back. "
        "If the learner makes a mistake, don't lecture: just use the correct form "
        "naturally in your reply."
    )

# The feedback instructions are a prompt that guides the AI's behavior in evaluating a learner's text.
def feedback_instructions(language: str) -> str:
    return (
        f"You are a {language} teacher checking one sentence written by a learner. "
        "Correct real mistakes only: grammar, spelling, accents, and wrong word choice. "
        "Ignore a missing capital letter or final full stop, since this is a chat. "
        "If the text is already correct, set is_correct to true, copy the text into "
        "corrected unchanged, and leave mistakes empty. "
        "For each mistake, give the wrong part as written, the corrected part, and a "
        "one-sentence explanation in English that a beginner can follow."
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

@app.post("/api/feedback")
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

@app.post("/api/cards")
def add_card(card: Card) -> Card:
    word = card.word.strip()
    if not word:
        raise HTTPException(status_code=400, detail="A Card needs a word.")

    if any(existing.word.lower() == word.lower() for existing in CARDS):
        raise HTTPException(status_code=409, detail=f"A Card for '{word}' already exists.")

    new_card = Card(word=word, meaning=card.meaning.strip(), example=card.example.strip())

    CARDS.append(new_card)
    return new_card