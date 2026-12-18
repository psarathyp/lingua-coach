import { useState } from 'react'
import Chat from './Chat'
import Flashcard from './Flashcard'
import './App.css'

type View = 'flashcards' | 'chat'

function App() {
  const [view, setView] = useState<View>('chat')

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

      {view === 'flashcards' ? <Flashcard /> : <Chat />}
    </main>
  )
}

export default App