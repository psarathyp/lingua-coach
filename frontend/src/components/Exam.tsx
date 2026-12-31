import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import AccentBar from './AccentBar'
import { useRecorder } from '../hooks/useRecorder'
import type { ExamAd, ExamMode, ExamResult, ExamStart } from '../types'
import './Exam.css'

const MAX_ANSWER_SECONDS = 60 // one spoken answer stops recording by itself after this
const TYPE_LIMITS: { value: number | null; label: string }[] = [
  { value: 600, label: '10 minutes' },
  { value: 900, label: '15 minutes' },
  { value: null, label: 'No limit' },
]
const TARGET_MIN = 10
const TARGET_MAX = 15
const MIN_MESSAGES = 3 // matches the backend

const AD_KINDS: { id: string | null; label: string }[] = [
  { id: null, label: 'Surprise me' },
  { id: 'job', label: 'Job offer' },
  { id: 'housing', label: 'Housing' },
  { id: 'leisure', label: 'Sports and leisure' },
  { id: 'course', label: 'Course or class' },
  { id: 'service', label: 'Service' },
  { id: 'trip', label: 'Trip' },
  { id: 'volunteering', label: 'Volunteering' },
  { id: 'event', label: 'Event' },
]

const LABELS = ['Not yet', 'A start', 'Getting there', 'Good', 'Excellent']

type Line = { role: 'user' | 'assistant'; content: string }
type Phase = 'intro' | 'running' | 'done'

function clock(seconds: number) {
  const s = Math.max(0, seconds)
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

async function postJson<T>(url: string, body: unknown): Promise<T> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(typeof data.detail === 'string' ? data.detail : `Server answered ${response.status}`)
  }
  return data as T
}

function Exam() {
  const [phase, setPhase] = useState<Phase>('intro')
  const [kind, setKind] = useState<string | null>(null)
  const [mode, setMode] = useState<ExamMode>('type')
  const [typeLimit, setTypeLimit] = useState<number | null>(600)
  const [timeLimit, setTimeLimit] = useState<number | null>(null) // of the running call
  const [recordingFor, setRecordingFor] = useState(0)
  const [transcribing, setTranscribing] = useState(false)
  const recorder = useRecorder()
  const [sessionId, setSessionId] = useState<number | null>(null)
  const [ad, setAd] = useState<ExamAd | null>(null)
  const [lines, setLines] = useState<Line[]>([])
  const [questions, setQuestions] = useState(0)
  const [elapsed, setElapsed] = useState(0)
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [scoring, setScoring] = useState(false)
  const [result, setResult] = useState<ExamResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  const inputRef = useRef<HTMLInputElement>(null)
  const caretRef = useRef<number | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)
  const linesRef = useRef<Line[]>([]) // the latest lines, for the timer's automatic finish

  const timed = timeLimit !== null
  const remaining = (timeLimit ?? 0) - elapsed
  const timeUp = timed && remaining <= 0
  const speaking = mode === 'speak'
  const candidateMessages = lines.filter((l) => l.role === 'user').length

  useEffect(() => {
    linesRef.current = lines
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [lines, busy])

  // The clock: one tick per second while the call is running.
  useEffect(() => {
    if (phase !== 'running') return
    const id = setInterval(() => setElapsed((s) => s + 1), 1000)
    return () => clearInterval(id)
  }, [phase])

  // When the time limit is reached, the call ends, like in the exam.
  useEffect(() => {
    if (phase === 'running' && timeUp && !scoring) {
      if (recorder.status === 'recording') recorder.stop() // time's up: drop the unfinished answer
      finish()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [timeUp, phase])

  // Count the seconds of the current spoken answer, and stop it at the maximum.
  useEffect(() => {
    if (recorder.status !== 'recording') {
      setRecordingFor(0)
      return
    }
    const id = setInterval(() => setRecordingFor((s) => s + 1), 1000)
    return () => clearInterval(id)
  }, [recorder.status])

  useEffect(() => {
    if (recordingFor >= MAX_ANSWER_SECONDS) stopAndSend()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [recordingFor])

  useLayoutEffect(() => {
    if (caretRef.current !== null && inputRef.current) {
      inputRef.current.focus()
      inputRef.current.setSelectionRange(caretRef.current, caretRef.current)
      caretRef.current = null
    }
  }, [draft])

  function insertAtCursor(text: string) {
    const input = inputRef.current
    const start = input?.selectionStart ?? draft.length
    const end = input?.selectionEnd ?? draft.length
    caretRef.current = start + text.length
    setDraft(draft.slice(0, start) + text + draft.slice(end))
  }

  async function start() {
    setBusy(true)
    setError(null)
    try {
      const data = await postJson<ExamStart>('/api/exam/section-a', {
        ad_kind: kind,
        mode,
        type_time_limit: typeLimit,
      })
      setSessionId(data.session_id)
      setTimeLimit(data.time_limit_seconds)
      setAd(data.ad)
      setLines([{ role: 'assistant', content: data.opening }])
      setQuestions(0)
      setElapsed(0)
      setResult(null)
      setPhase('running')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = draft.trim()
    if (!text) return
    setDraft('')
    sendText(text)
  }

  // Sends one thing the candidate said (typed or transcribed) and gets the examiner's answer.
  async function sendText(text: string) {
    if (busy || timeUp || sessionId === null) return
    const updated: Line[] = [...linesRef.current, { role: 'user', content: text }]
    setLines(updated)
    setBusy(true)
    setError(null)
    try {
      const data = await postJson<{ reply: string; questions_in_last_message: number }>(
        `/api/exam/${sessionId}/turn`,
        { messages: updated },
      )
      setQuestions((n) => n + data.questions_in_last_message)
      setLines((prev) => [...prev, { role: 'assistant', content: data.reply }])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  async function stopAndSend() {
    const recording = await recorder.stop()
    if (!recording) return
    setTranscribing(true)
    setError(null)
    try {
      const form = new FormData()
      form.append('audio', recording.blob, recording.filename)
      const response = await fetch('/api/speech/transcribe', { method: 'POST', body: form })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(typeof data.detail === 'string' ? data.detail : `Server answered ${response.status}`)
      }
      await sendText(data.text)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setTranscribing(false)
    }
  }

  async function finish() {
    if (sessionId === null) return
    const current = linesRef.current
    if (current.filter((l) => l.role === 'user').length < MIN_MESSAGES) {
      setError(`Time's up, but there's too little to mark. Ask at least ${MIN_MESSAGES} things next time.`)
      setPhase('done')
      return
    }
    setScoring(true)
    setError(null)
    try {
      const data = await postJson<ExamResult>(`/api/exam/${sessionId}/finish`, {
        messages: current,
        seconds_used: Math.min(elapsed, 3600),
      })
      setResult(data)
      setPhase('done')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setScoring(false)
    }
  }

  // ---------- Before starting ----------
  if (phase === 'intro') {
    return (
      <section className="exam">
        <h2 className="exam-title">TEF Canada oral, section A</h2>
        <p className="exam-lead">
          You'll see an everyday advertisement. Phone the number in it to find out more: the
          examiner plays the person who answers, and only tells you what you ask. Aim for 10 to
          15 questions, stay polite (vous), and keep it sounding like a real call: say why you're
          calling, react to the answers, and close the call properly.
        </p>

        <div className="exam-kinds" role="radiogroup" aria-label="Type of advertisement">
          {AD_KINDS.map((k) => (
            <button
              key={k.label}
              role="radio"
              aria-checked={kind === k.id}
              className={kind === k.id ? 'chip active' : 'chip'}
              onClick={() => setKind(k.id)}
            >
              {k.label}
            </button>
          ))}
        </div>

        <div className="exam-modes" role="radiogroup" aria-label="How you'll answer">
          <button
            role="radio"
            aria-checked={mode === 'type'}
            className={mode === 'type' ? 'exam-mode active' : 'exam-mode'}
            onClick={() => setMode('type')}
          >
            <strong>Type</strong>
            <span>More time, to learn the task and build your questions.</span>
          </button>
          <button
            role="radio"
            aria-checked={mode === 'speak'}
            className={mode === 'speak' ? 'exam-mode active' : 'exam-mode'}
            onClick={() => setMode('speak')}
            disabled={recorder.status === 'unsupported'}
          >
            <strong>Speak</strong>
            <span>
              {recorder.status === 'unsupported'
                ? "This browser can't record audio."
                : 'Five minutes, like the real exam. Uses your microphone.'}
            </span>
          </button>
        </div>

        {mode === 'type' && (
          <div className="exam-limits" role="radiogroup" aria-label="Time limit">
            {TYPE_LIMITS.map((l) => (
              <button
                key={l.label}
                role="radio"
                aria-checked={typeLimit === l.value}
                className={typeLimit === l.value ? 'chip active' : 'chip'}
                onClick={() => setTypeLimit(l.value)}
              >
                {l.label}
              </button>
            ))}
          </div>
        )}

        <button className="btn-primary exam-start" onClick={start} disabled={busy}>
          {busy ? 'Preparing the advertisement…' : 'Show me the advertisement'}
        </button>
        {error && <p className="error-text">{error}</p>}
      </section>
    )
  }

  // ---------- During the call, and the marks afterwards ----------
  const meterMax = TARGET_MAX + 3
  return (
    <section className="exam">
      {ad && (
        <article className="ad">
          <span className="ad-pin" aria-hidden="true" />
          <h3 className="ad-title">{ad.title}</h3>
          <p className="ad-body">{ad.body}</p>
        </article>
      )}

      {phase === 'running' && (
        <>
          <p className="exam-task">
            Vous téléphonez pour obtenir plus d'informations. Posez une dizaine de questions.
          </p>

          <div className="exam-meters">
            <div className={timed && remaining <= 60 ? 'exam-clock warning' : 'exam-clock'}>
              <span className="exam-clock-time">{timed ? clock(remaining) : clock(elapsed)}</span>
              <span className="exam-clock-label">{timed ? 'left' : 'so far'}</span>
            </div>

            <div className="question-meter">
              <div className="question-meter-label">
                <strong>{questions}</strong> {questions === 1 ? 'question' : 'questions'} asked
                <span> (aim for {TARGET_MIN} to {TARGET_MAX})</span>
              </div>
              <div className="question-meter-bar">
                <span style={{ width: `${Math.min(questions, meterMax) / meterMax * 100}%` }} />
                <i style={{ left: `${(TARGET_MIN / meterMax) * 100}%` }} />
                <i style={{ left: `${(TARGET_MAX / meterMax) * 100}%` }} />
              </div>
            </div>
          </div>
        </>
      )}

      <div className="exam-call">
        {lines.map((line, i) => (
          <div key={i} className={`call-line ${line.role}`}>
            <span className="call-who">{line.role === 'user' ? 'You' : 'Examiner'}</span>
            <p>{line.content}</p>
          </div>
        ))}
        {busy && <p className="call-typing">…</p>}
        <div ref={bottomRef} />
      </div>

      {phase === 'running' && speaking && (
        <div className="speak-controls">
          {recorder.status === 'recording' ? (
            <button className="mic recording" onClick={stopAndSend}>
              <span className="mic-dot" aria-hidden="true" />
              Stop and send ({MAX_ANSWER_SECONDS - recordingFor}s)
            </button>
          ) : (
            <button
              className="mic"
              onClick={recorder.start}
              disabled={busy || transcribing || timeUp || scoring || recorder.status === 'denied'}
            >
              <span className="mic-dot" aria-hidden="true" />
              {transcribing ? 'Transcribing…' : busy ? 'The examiner is answering…' : 'Speak'}
            </button>
          )}
          {recorder.status === 'denied' ? (
            <p className="error-text">
              The microphone is blocked. Allow it in your browser's address bar, or start a typed
              practice instead.
            </p>
          ) : (
            <p className="speak-hint">Click Speak, ask your question out loud, then click Stop and send.</p>
          )}
          <button
            className="btn-quiet exam-hangup"
            onClick={finish}
            disabled={busy || transcribing || scoring || recorder.status === 'recording' || candidateMessages < MIN_MESSAGES}
          >
            {scoring ? 'Marking your call…' : 'Hang up and get my marks'}
          </button>
        </div>
      )}

      {phase === 'running' && !speaking && (
        <>
          <form className="chat-input" onSubmit={send}>
            <input
              ref={inputRef}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Posez votre question…"
              disabled={timeUp || scoring}
            />
            <button type="submit" className="btn-primary" disabled={busy || timeUp || scoring || !draft.trim()}>
              Send
            </button>
          </form>
          <AccentBar language="French" onInsert={insertAtCursor} disabled={timeUp || scoring} />
          <button
            className="btn-quiet exam-hangup"
            onClick={finish}
            disabled={busy || scoring || candidateMessages < MIN_MESSAGES}
          >
            {scoring ? 'Marking your call…' : 'Hang up and get my marks'}
          </button>
        </>
      )}

      {error && <p className="error-text">{error}</p>}

      {phase === 'done' && result && (
        <div className="exam-result">
          <div className="exam-result-head">
            <div>
              <span className="exam-result-number">{result.question_count}</span>
              <span className="exam-result-caption">relevant questions</span>
            </div>
            <div>
              <span className="exam-result-number">{result.estimated_level}</span>
              <span className="exam-result-caption">estimated level</span>
            </div>
            <div>
              <span className="exam-result-number">{clock(elapsed)}</span>
              <span className="exam-result-caption">
                {result.mode === 'speak'
                  ? 'spoken, 5-minute limit'
                  : result.time_limit_seconds
                    ? `typed, ${result.time_limit_seconds / 60}-minute limit`
                    : 'typed, no limit'}
              </span>
            </div>
          </div>

          <div className="exam-ratings">
            {[
              ['Variety of questions', result.question_variety],
              ['Politeness', result.politeness],
              ['Natural flow', result.interaction],
              ['Language', result.language],
            ].map(([name, value]) => (
              <div className="rating" key={name as string}>
                <span className="rating-name">{name}</span>
                <span className="rating-dots" aria-label={`${value} out of 4`}>
                  {[1, 2, 3, 4].map((n) => (
                    <span key={n} className={n <= (value as number) ? 'rating-dot on' : 'rating-dot'} />
                  ))}
                </span>
                <span className="rating-label">{LABELS[value as number]}</span>
              </div>
            ))}
          </div>

          <p className="exam-summary">{result.summary}</p>

          <h4>The questions you asked</h4>
          <ol>
            {result.questions_asked.map((q, i) => (
              <li key={i}>{q}</li>
            ))}
          </ol>

          {result.missed_information.length > 0 && (
            <>
              <h4>You could also have asked about</h4>
              <ul>
                {result.missed_information.map((m, i) => (
                  <li key={i}>{m}</li>
                ))}
              </ul>
            </>
          )}

          {result.better_questions.length > 0 && (
            <>
              <h4>More natural ways to ask</h4>
              <ul>
                {result.better_questions.map((m, i) => (
                  <li key={i}>{m}</li>
                ))}
              </ul>
            </>
          )}

          <details className="exam-facts">
            <summary>Everything the examiner knew</summary>
            <ul>
              {result.hidden_facts.map((f, i) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </details>
        </div>
      )}

      {phase === 'done' && (
        <button className="btn-primary exam-again" onClick={() => setPhase('intro')}>
          Try another advertisement
        </button>
      )}
    </section>
  )
}

export default Exam
