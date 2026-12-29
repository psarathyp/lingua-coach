import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { Dispatch, FormEvent, SetStateAction } from 'react'
import AccentBar from './AccentBar'
import FeedbackNote from './FeedbackNote'
import PracticeResultCard from './PracticeResultCard'
import { sameWord } from '../types'
import type {
  Card,
  Feedback,
  Message,
  PracticeConcept,
  PracticeOptions,
  PracticeResult,
} from '../types'
import './Chat.css'

const MIN_MESSAGES_TO_FINISH = 3 // matches the backend's MIN_LEARNER_MESSAGES

type ChatProps = {
  language: string
  onLanguageChange: (value: string) => void
  languages: string[]
  messages: Message[]
  setMessages: Dispatch<SetStateAction<Message[]>>
  cards: Card[]
  onCardSaved: (card: Card) => void
  conceptId: number | null // null means free conversation
  onConceptChange: (conceptId: number | null) => void
  result: PracticeResult | null
  setResult: Dispatch<SetStateAction<PracticeResult | null>>
}

function readError(data: { detail?: unknown }, status: number) {
  return typeof data.detail === 'string' ? data.detail : `Server answered ${status}`
}

function Chat({
  language,
  onLanguageChange,
  languages,
  messages,
  setMessages,
  cards,
  onCardSaved,
  conceptId,
  onConceptChange,
  result,
  setResult,
}: ChatProps) {
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)
  const [finishing, setFinishing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [options, setOptions] = useState<PracticeOptions | null>(null)

  const bottomRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const caretRef = useRef<number | null>(null) // where to put the cursor after an accent is added

  // Scroll to the newest message whenever the list grows.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending, result])

  // Load the practice topics, and reload them after a result so mastery is fresh.
  useEffect(() => {
    fetch('/api/practice/options')
      .then((response) => (response.ok ? response.json() : null))
      .then((data: PracticeOptions | null) => setOptions(data))
      .catch(() => setOptions(null))
  }, [result])

  const concept: PracticeConcept | undefined = options?.concepts.find((c) => c.id === conceptId)
  const practising = conceptId !== null
  // In practice mode the language is the learner's, not the dropdown's.
  const chatLanguage = practising && options ? options.language : language
  const learnerMessages = messages.filter((m) => m.role === 'user').length

  // After React puts the new text in the box, move the cursor to just after the
  // inserted letter. A layout effect runs before the browser handles the next key.
  useLayoutEffect(() => {
    if (caretRef.current !== null && inputRef.current) {
      inputRef.current.focus()
      inputRef.current.setSelectionRange(caretRef.current, caretRef.current)
      caretRef.current = null
    }
  }, [draft])

  // Put a letter from the accent bar where the cursor is (replacing any selection).
  function insertAtCursor(text: string) {
    const input = inputRef.current
    const start = input?.selectionStart ?? draft.length
    const end = input?.selectionEnd ?? draft.length
    caretRef.current = start + text.length
    setDraft(draft.slice(0, start) + text + draft.slice(end))
  }

  function startNewConversation() {
    setMessages([])
    setResult(null)
    setError(null)
  }

  function changeLanguage(newLanguage: string) {
    onLanguageChange(newLanguage)
    startNewConversation()
  }

  function changeTopic(value: string) {
    onConceptChange(value === '' ? null : Number(value))
    startNewConversation()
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

  async function requestFeedback(messageId: string, text: string) {
    let feedback: Feedback | undefined
    try {
      const response = await fetch('/api/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language: chatLanguage, text }),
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

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault() // stop the browser from reloading the page

    const text = draft.trim()
    if (!text || sending || result) return

    const userMessage: Message = { id: crypto.randomUUID(), role: 'user', content: text }
    const updated = [...messages, userMessage]
    setMessages(updated)
    setDraft('')
    setSending(true)
    setError(null)

    requestFeedback(userMessage.id, text) // runs alongside the chat request

    const history = updated.map(({ role, content }) => ({ role, content }))
    const [url, body] = practising
      ? ['/api/practice/chat', { concept_id: conceptId, messages: history }]
      : ['/api/chat', { language, messages: history }]

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(readError(data, response.status))
      }

      const reply: Message = { id: crypto.randomUUID(), role: 'assistant', content: data.reply }
      setMessages((prev) => [...prev, reply])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setSending(false)
    }
  }

  async function finishPractice() {
    if (!practising) return
    setFinishing(true)
    setError(null)
    try {
      const response = await fetch('/api/practice/finish', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          concept_id: conceptId,
          messages: messages.map(({ role, content }) => ({ role, content })),
        }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(readError(data, response.status))
      }
      setResult(data as PracticeResult)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setFinishing(false)
    }
  }

  const busy = sending || finishing

  return (
    <section className="chat">
      <div className="chat-header">
        <label>
          Topic{' '}
          <select
            value={conceptId ?? ''}
            onChange={(e) => changeTopic(e.target.value)}
            disabled={busy || !options}
          >
            <option value="">Free conversation</option>
            {options && options.suggested.length > 0 && (
              <optgroup label={`Suggested for you (${options.level})`}>
                {options.suggested.map((c) => (
                  <option key={`s${c.id}`} value={c.id}>
                    {c.name} ({Math.round(c.mastery * 100)}% mastered)
                  </option>
                ))}
              </optgroup>
            )}
            {options && (
              <optgroup label="All topics">
                {options.concepts.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.level})
                  </option>
                ))}
              </optgroup>
            )}
          </select>
        </label>

        {!practising && (
          <label>
            Language{' '}
            <select
              value={language}
              onChange={(e) => changeLanguage(e.target.value)}
              disabled={busy}
            >
              {languages.map((lang) => (
                <option key={lang} value={lang}>
                  {lang}
                </option>
              ))}
            </select>
          </label>
        )}

        <button
          type="button"
          className="btn-quiet"
          onClick={startNewConversation}
          disabled={busy || messages.length === 0}
        >
          New conversation
        </button>
      </div>

      {practising && concept && (
        <div className="practice-banner">
          Practising <strong>{concept.name}</strong> ({concept.level}). Try to use it in your
          answers.
        </div>
      )}

      <div className="chat-messages">
        {messages.length === 0 && (
          <p className="chat-empty">
            {practising ? 'Say hello to start the practice.' : `Say hello in ${language} to start.`}
          </p>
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

        {result && concept && <PracticeResultCard result={result} conceptName={concept.name} />}

        {error && <p className="chat-error error-text">{error}</p>}

        <div ref={bottomRef} />
      </div>

      {practising && !result && (
        <button
          type="button"
          className="btn-quiet finish"
          onClick={finishPractice}
          disabled={busy || learnerMessages < MIN_MESSAGES_TO_FINISH}
          title={
            learnerMessages < MIN_MESSAGES_TO_FINISH
              ? `Send at least ${MIN_MESSAGES_TO_FINISH} messages first`
              : undefined
          }
        >
          {finishing ? 'Scoring…' : 'Finish and get my score'}
        </button>
      )}

      <form className="chat-input" onSubmit={handleSubmit}>
        <input
          ref={inputRef}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder={result ? 'Start a new conversation to keep going' : `Write in ${chatLanguage}…`}
          disabled={!!result}
        />
        <button type="submit" className="btn-primary" disabled={busy || !draft.trim() || !!result}>
          Send
        </button>
      </form>

      <AccentBar language={chatLanguage} onInsert={insertAtCursor} disabled={!!result} />
    </section>
  )
}

export default Chat
