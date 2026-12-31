import { useEffect, useState } from 'react'
import Conversation from './components/Conversation'
import Exam from './components/Exam'
import Flashcard from './components/Flashcard'
import Learn from './components/Learn'
import Placement from './components/Placement'
import { sameWord } from './types'
import type { Card, Message, ScenarioResult } from './types'
import './App.css'

type View = 'chat' | 'learn' | 'exam' | 'flashcards' | 'placement'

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
  const [scenarioSlug, setScenarioSlug] = useState<string | null>(null)
  const [inChat, setInChat] = useState(false) // false shows the list of scenarios
  const [scenarioResult, setScenarioResult] = useState<ScenarioResult | null>(null)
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
              className={`tab tab-chat ${view === 'chat' ? 'active' : ''}`}
              onClick={() => setView('chat')}
            >
              Conversation
            </button>
            <button
              className={`tab tab-learn ${view === 'learn' ? 'active' : ''}`}
              onClick={() => setView('learn')}
            >
              Learn
            </button>
            <button
              className={`tab tab-exam ${view === 'exam' ? 'active' : ''}`}
              onClick={() => setView('exam')}
            >
              Exam practice
            </button>
            <button
              className={`tab tab-cards ${view === 'flashcards' ? 'active' : ''}`}
              onClick={() => setView('flashcards')}
            >
              Flashcards ({cards.length})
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
          <Conversation
            language={language}
            onLanguageChange={(value) => {
              if (isLanguage(value)) setLanguage(value)
            }}
            languages={Object.values(LANGUAGES)}
            messages={messages}
            setMessages={setMessages}
            cards={cards}
            onCardSaved={addCard}
            scenarioSlug={scenarioSlug}
            onScenarioChange={setScenarioSlug}
            inChat={inChat}
            setInChat={setInChat}
            result={scenarioResult}
            setResult={setScenarioResult}
          />
        )}

        {view === 'learn' && <Learn />}

        {view === 'exam' && <Exam />}

        {view === 'placement' && <Placement />}
      </main>
    </div>
  )
}

export default App