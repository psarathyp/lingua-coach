import { useEffect, useState } from 'react'
import Chat from './components/Chat'
import Flashcard from './components/Flashcard'
import Placement from './components/Placement'
import { sameWord } from './types'
import type { Card, Message, PracticeResult } from './types'
import './App.css'

type View = 'flashcards' | 'chat' | 'placement'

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
  const [conceptId, setConceptId] = useState<number | null>(null)
  const [practiceResult, setPracticeResult] = useState<PracticeResult | null>(null)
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
    <div className="page">
      <header className="masthead">
        <div className="masthead-inner">
          <h1 className="wordmark">Lingua Coach</h1>
          <p className="tagline">Ton cahier de français</p>

          <nav className="tabs">
            <button
              className={`tab tab-cards ${view === 'flashcards' ? 'active' : ''}`}
              onClick={() => setView('flashcards')}
            >
              Flashcards ({cards.length})
            </button>
            <button
              className={`tab tab-chat ${view === 'chat' ? 'active' : ''}`}
              onClick={() => setView('chat')}
            >
              Conversation
            </button>
            <button
              className={`tab tab-placement ${view === 'placement' ? 'active' : ''}`}
              onClick={() => setView('placement')}
            >
              Placement
            </button>
          </nav>
        </div>
      </header>

      <main className="sheet">
        {view === 'flashcards' && (
          <Flashcard
            cards={cards}
            loading={cardsLoading}
            error={cardsError}
            index={cardIndex}
            setIndex={setCardIndex}
          />
        )}

        {view === 'chat' && (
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
            conceptId={conceptId}
            onConceptChange={setConceptId}
            result={practiceResult}
            setResult={setPracticeResult}
          />
        )}

        {view === 'placement' && <Placement />}
  </main>
    </div>
  )
}

export default App