import { useState } from "react";
import './Flashcard.css';

type Card = {
    word: string;
    meaning: string;
    example: string;
}

const cards: Card[] = [
    { word: 'bonjour', meaning: 'hello', example: 'Bonjour, comment ça va ?' },
    { word: 'merci', meaning: 'thank you', example: 'Merci beaucoup !' },
    { word: 'le livre', meaning: 'the book', example: "J'aime ce livre." },
    { word: 'manger', meaning: 'to eat', example: 'Nous mangeons à midi.' },
    { word: 'la gare', meaning: 'the train station', example: 'La gare est près d’ici.' },
];

function Flashcard() {
    const [index, setIndex] = useState(0);
    const [flipped, setFlipped] = useState(false);

    const card = cards[index];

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