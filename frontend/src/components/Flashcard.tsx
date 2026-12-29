import { useState } from 'react'
import type { Dispatch, SetStateAction } from 'react'
import type { Card } from '../types'
import './Flashcard.css'

type FlashcardProps = {
  cards: Card[]
  loading: boolean
  error: string | null
  index: number
  setIndex: Dispatch<SetStateAction<number>>
}

function Flashcard({ cards, loading, error, index, setIndex }: FlashcardProps) {
  const [flipped, setFlipped] = useState(false)

  if (loading) {
    return <p>Loading cards…</p>
  }

  if (error) {
    return <p className="error-text">Couldn't load cards: {error}</p>
  }

  if (cards.length === 0) {
    return <p>No cards yet.</p>
  }

  const card = cards[index]

  function goNext() {
    setIndex((index + 1) % cards.length)
    setFlipped(false)
  }

  function goPrevious() {
    setIndex((index - 1 + cards.length) % cards.length)
    setFlipped(false)
  }

  return (
    <section className="flashcard">
      <p className="progress">
        Card {index + 1} of {cards.length}
      </p>

      <button
        className={flipped ? 'card-face flipped' : 'card-face'}
        onClick={() => setFlipped(!flipped)}
      >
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
        <button className="btn-quiet" onClick={goPrevious}>
          Previous
        </button>
        <button className="btn-primary" onClick={goNext}>
          Next card
        </button>
      </div>
    </section>
  )
}

export default Flashcard
