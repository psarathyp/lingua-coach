import { useState, type Dispatch, type SetStateAction } from 'react'
import Chat from './Chat'
import Flashcard from './Flashcard'
import type { Message } from './types'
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
  const [cardIndex, setCardIndex] = useState(0)

  // Lifted up from Chat, so the conversation survives switching tabs.
  const [language, setLanguage] = useState<Language>(LANGUAGES.French)
  const [messages, setMessages] = useState<Message[]>([])

  // Keep Chat's string-based setter compatible while validating its values.
  const setChatLanguage: Dispatch<SetStateAction<string>> = (action) => {
    setLanguage((current) => {
      const next = typeof action === 'function' ? action(current) : action
      return isLanguage(next) ? next : current
    })
  }

  return (
    <main>
      <h1>Lingua Coach</h1>

      <nav className="tabs">
        <button
          className={view === 'flashcards' ? 'active' : ''}
          onClick={() => setView('flashcards')}
        >
          Flashcards
        </button>
        <button
          className={view === 'chat' ? 'active' : ''}
          onClick={() => setView('chat')}
        >
          Conversation
        </button>
      </nav>

      {view === 'flashcards' ? (
        <Flashcard index={cardIndex} setIndex={setCardIndex} />
      ) : (
        <Chat
          language={language}
          onLanguageChange={(value) => {
            if (isLanguage(value)) setLanguage(value)
          }}
          languages={Object.values(LANGUAGES)}
          messages={messages}
          setMessages={setMessages}
        />
      )}
    </main>
  )
}

export default App