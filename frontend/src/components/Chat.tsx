import { useEffect, useRef, useState } from 'react'
import type { Dispatch, FormEvent, SetStateAction } from 'react'
import FeedbackNote from './FeedbackNote'
import { sameWord } from '../types'
import type { Card, Feedback, Message } from '../types'
import './Chat.css'

type ChatProps = {
  language: string
  onLanguageChange: (value: string) => void
  languages: string[]
  messages: Message[]
  setMessages: Dispatch<SetStateAction<Message[]>>
  cards: Card[]
  onCardSaved: (card: Card) => void
}

function Chat({
  language,
  onLanguageChange,
  languages,
  messages,
  setMessages,
  cards,
  onCardSaved,
}: ChatProps) {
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
    onLanguageChange(newLanguage)
    startNewConversation()
  }

  async function requestFeedback(messageId: string, text: string) {
    let feedback: Feedback | undefined
    try {
      const response = await fetch('/api/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language, text }),
      })
      if (response.ok) {
        feedback = await response.json()
      }
    } catch {
      // network problem: handled below the same way as a bad response
    }

    setMessages((prev) =>
      prev.map((m) =>
        m.id === messageId ? { ...m, feedback, feedbackFailed: !feedback } : m,
      ),
    )
  }

  // One card per corrected sentence: the front is the whole sentence,
  // the back lists what was fixed and why.
  function cardFromFeedback(feedback: Feedback): Card {
    return {
      word: feedback.corrected,
      meaning: feedback.mistakes.map((m) => `${m.original} → ${m.correction}`).join('; '),
      example: feedback.mistakes.map((m) => m.explanation).join(' '),
    }
  }

  function isSaved(feedback?: Feedback) {
    return !!feedback && cards.some((card) => sameWord(card.word, feedback.corrected))
  }

  async function saveCorrection(feedback: Feedback): Promise<boolean> {
    const card = cardFromFeedback(feedback)

    try {
      const response = await fetch('/api/cards', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(card),
      })
      // 409 means the backend already has it, which is fine too.
      if (response.ok || response.status === 409) {
        onCardSaved(card)
        return true
      }
      return false
    } catch {
      return false
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault() // stop the browser from reloading the page

    const text = draft.trim()
    if (!text || sending) return

    const userMessage: Message = { id: crypto.randomUUID(), role: 'user', content: text }
    const updated = [...messages, userMessage]
    setMessages(updated)
    setDraft('')
    setSending(true)
    setError(null)

    requestFeedback(userMessage.id, text) // runs alongside the chat request

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          language,
          messages: updated.map(({ role, content }) => ({ role, content })),
        }),
      })

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        const detail =
          typeof data.detail === 'string' ? data.detail : `Server answered ${response.status}`
        throw new Error(detail)
      }

      const reply: Message = { id: crypto.randomUUID(), role: 'assistant', content: data.reply }
      setMessages((prev) => [...prev, reply])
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
            {languages.map((lang) => (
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

        {messages.map((message) => (
          <div key={message.id} className={`turn ${message.role}`}>
            <div className={`bubble ${message.role}`}>{message.content}</div>
            {message.role === 'user' && (
              <FeedbackNote
                feedback={message.feedback}
                failed={message.feedbackFailed}
                saved={isSaved(message.feedback)}
                onSave={() => saveCorrection(message.feedback!)}
              />
            )}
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