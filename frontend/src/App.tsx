import { useEffect, useState } from 'react'
import Chat from './Chat'
import Flashcard from './Flashcard'
import { sameWord } from './types'
import type { Card, Message } from './types'
import './App.css'

type View = 'flashcards' | 'chat'

const LANGUAGES = {
  French: 'French',
  Spanish: 'Spanish',
  German: 'German',
  Italian: 'Italian',
  English: 'English',
} as const

type Language = (typeof LANGUAGES)[keyof typeof LANGUAGES]

function isLanguage(value: string): value is Language {
  return (Object.values(LANGUAGES) as string[]).includes(value)
}

function App() {
  const [view, setView] = useState<View>('chat')

  // Lifted up from Chat, so the conversation survives switching tabs.
  const [language, setLanguage] = useState<Language>(LANGUAGES.French)
  const [messages, setMessages] = useState<Message[]>([])
  const [cardIndex, setCardIndex] = useState(0)

  // Lifted up from Flashcard, so the tab label and the chat can use them too.
  const [cards, setCards] = useState<Card[]>([])
  const [cardsLoading, setCardsLoading] = useState(true)
  const [cardsError, setCardsError] = useState<string | null>(null)

  useEffect(() => {
    fetch('/api/cards')
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Server answered ${response.status}`)
        }
        return response.json()
      })
      .then((data: Card[]) => setCards(data))
      .catch((err: Error) => setCardsError(err.message))
      .finally(() => setCardsLoading(false))
  }, [])

  function addCard(card: Card) {
    setCards((prev) => (prev.some((c) => sameWord(c.word, card.word)) ? prev : [...prev, card]))
  }

  return (
    <main>
      <h1>Lingua Coach</h1>

      <nav className="tabs">
        <button
          className={view === 'flashcards' ? 'active' : ''}
          onClick={() => setView('flashcards')}
        >
          Flashcards ({cards.length})
        </button>
        <button
          className={view === 'chat' ? 'active' : ''}
          onClick={() => setView('chat')}
        >
          Conversation
        </button>
      </nav>

      {view === 'flashcards' ? (
        <Flashcard
          cards={cards}
          loading={cardsLoading}
          error={cardsError}
          index={cardIndex}
          setIndex={setCardIndex}
        />
      ) : (
        <Chat
          language={language}
          onLanguageChange={(value) => {
            if (isLanguage(value)) setLanguage(value)
          }}
          languages={Object.values(LANGUAGES)}
          messages={messages}
          setMessages={setMessages}
          cards={cards}
          onCardSaved={addCard}
        />
      )}
    </main>
  )
}

export default App