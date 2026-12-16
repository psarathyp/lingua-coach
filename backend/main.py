from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Lingua Coach API")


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


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/cards")
def get_cards() -> list[Card]:
    return CARDS

# Add an endpoint that returns one card by its position, so that /api/cards/0 returns bonjour and /api/cards/2 returns le livre.
@app.get("/api/cards/{index}")
def get_card(index: int) -> Card:
    return CARDS[index]