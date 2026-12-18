import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import './Chat.css'

type Message = {
  role: 'user' | 'assistant'
  content: string
}

const LANGUAGES = ['French', 'Spanish', 'German', 'Italian', 'English']

function Chat() {
  const [language, setLanguage] = useState('French')
  const [messages, setMessages] = useState<Message[]>([])
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const bottomRef = useRef<HTMLDivElement>(null)

  // Scroll to the newest message whenever the list grows.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  function startNewConversation() {
    setMessages([])
    setError(null)
  }

  function changeLanguage(newLanguage: string) {
    setLanguage(newLanguage)
    startNewConversation()
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault() // stop the browser from reloading the page

    const text = draft.trim()
    if (!text || sending) return

    const updated: Message[] = [...messages, { role: 'user', content: text }]
    setMessages(updated)
    setDraft('')
    setSending(true)
    setError(null)

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language, messages: updated }),
      })

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        const detail =
          typeof data.detail === 'string' ? data.detail : `Server answered ${response.status}`
        throw new Error(detail)
      }

      setMessages([...updated, { role: 'assistant', content: data.reply }])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setSending(false)
    }
  }

  return (
    <section className="chat">
      <div className="chat-header">
        <label>
          Practise in{' '}
          <select
            value={language}
            onChange={(e) => changeLanguage(e.target.value)}
            disabled={sending}
          >
            {LANGUAGES.map((lang) => (
              <option key={lang} value={lang}>
                {lang}
              </option>
            ))}
          </select>
        </label>

        <button
          type="button"
          onClick={startNewConversation}
          disabled={sending || messages.length === 0}
        >
          New conversation
        </button>
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <p className="chat-empty">Say hello in {language} to start.</p>
        )}

        {messages.map((message, i) => (
          <div key={i} className={`bubble ${message.role}`}>
            {message.content}
          </div>
        ))}

        {sending && <div className="bubble assistant typing">…</div>}

        {error && <p className="chat-error">{error}</p>}

        <div ref={bottomRef} />
      </div>

      <form className="chat-input" onSubmit={handleSubmit}>
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder={`Write in ${language}…`}
        />
        <button type="submit" disabled={sending || !draft.trim()}>
          Send
        </button>
      </form>
    </section>
  )
}

export default Chat