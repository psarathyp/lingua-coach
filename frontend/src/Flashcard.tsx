import { useState, useEffect } from "react";
import type { Dispatch, SetStateAction } from 'react';
import './Flashcard.css';

type Card = {
    word: string;
    meaning: string;
    example: string;
}

type FlashcardProps = {
  index: number
  setIndex: Dispatch<SetStateAction<number>>
}

function Flashcard({ index, setIndex }: FlashcardProps) {

    const [cards, setCards] = useState<Card[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [flipped, setFlipped] = useState(false);

    useEffect(() => {
        fetch('/api/cards')
        .then((response) => {
            if (!response.ok) {
            throw new Error(`Server answered ${response.status}`)
            }
            return response.json()
        })
        .then((data: Card[]) => setCards(data))
        .catch((err: Error) => setError(err.message))
        .finally(() => setLoading(false))
    }, [])

    if (loading) {
        return <p>Loading cards…</p>
    }

    if (error) {
        return <p className="error">Couldn't load cards: {error}</p>
    }

    if (cards.length === 0) {
        return <p>No cards yet.</p>
    }

    const card = cards[index]

    function goNext() {
        setIndex((index + 1) % cards.length);
        setFlipped(false);
    }

    function goPrev() {
        setIndex((index - 1 + cards.length) % cards.length);
        setFlipped(false);
    }

    return (
        <section className="flashcard">
                <p className="progress">
                    Card {index + 1} of {cards.length}
                </p>

            <button className="card-face" onClick={() => setFlipped(!flipped)}>
                {flipped ? (
                    <>
                        <span className="meaning">{card.meaning}</span>
                        <span className="example">{card.example}</span>
                    </>
                ) : (
                    <span className="word">{card.word}</span>
                )}
            </button>
            <p className="hint">Click the card to flip it</p>
            <div className="controls">
                <button onClick={goNext}>Next</button>
                <button onClick={goPrev}>Previous</button>
            </div>

        </section>
    )

}
export default Flashcard