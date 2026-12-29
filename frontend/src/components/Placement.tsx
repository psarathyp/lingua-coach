import { useState } from 'react'
import type { AnswerFeedback, PlacementQuestion, PlacementState } from '../types'
import './Placement.css'

type Phase = 'intro' | 'question' | 'answered' | 'done'

async function postJson<T>(url: string, body?: unknown): Promise<T> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(typeof data.detail === 'string' ? data.detail : `Server answered ${response.status}`)
  }
  return data as T
}

function Placement() {
  const [phase, setPhase] = useState<Phase>('intro')
  const [testId, setTestId] = useState<number | null>(null)
  const [question, setQuestion] = useState<PlacementQuestion | null>(null)
  const [chosen, setChosen] = useState<number | null>(null)
  const [feedback, setFeedback] = useState<AnswerFeedback | null>(null)
  const [next, setNext] = useState<PlacementState | null>(null) // what comes after "Next"
  const [level, setLevel] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function start() {
    setLoading(true)
    setError(null)
    try {
      const state = await postJson<PlacementState>('/api/placement')
      setTestId(state.test_id)
      setQuestion(state.question)
      setChosen(null)
      setFeedback(null)
      setLevel(null)
      setPhase('question')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  async function choose(index: number) {
    if (!question || testId === null || phase !== 'question') return
    setChosen(index)
    setLoading(true)
    setError(null)
    try {
      const state = await postJson<PlacementState>(`/api/placement/${testId}/answer`, {
        question_id: question.id,
        choice_index: index,
      })
      setFeedback(state.last_answer)
      setNext(state)
      setPhase('answered')
    } catch (err) {
      setChosen(null)
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  function goOn() {
    if (!next) return
    if (next.status === 'done') {
      setLevel(next.result_level)
      setPhase('done')
      return
    }
    setQuestion(next.question)
    setChosen(null)
    setFeedback(null)
    setPhase('question')
  }

  function optionClass(index: number) {
    if (phase !== 'answered' || !feedback) {
      return chosen === index ? 'option chosen' : 'option'
    }
    if (index === feedback.correct_index) return 'option right'
    if (index === chosen) return 'option wrong'
    return 'option'
  }

  if (phase === 'intro') {
    return (
      <section className="placement">
        <h2>Find your level</h2>
        <p>
          A short multiple-choice quiz. It starts easy and gets harder as long as you keep
          getting answers right, so it usually takes 5 to 15 questions. Don't guess wildly:
          picking an answer you're unsure of is fine, but the result is only as good as the
          answers.
        </p>
        <button className="btn-primary" onClick={start} disabled={loading}>
          {loading ? 'Writing your first question…' : 'Start the placement test'}
        </button>
        {error && <p className="placement-error error-text">{error}</p>}
      </section>
    )
  }

  if (phase === 'done') {
    return (
      <section className="placement">
        <h2>
          Your level is <span className="level-badge">{level}</span>
        </h2>
        <p>
          All four skills (reading, listening, writing and speaking) now start at {level}. Your
          answers also gave the app a first idea of which concepts you already know.
        </p>
        <button className="btn-primary" onClick={start} disabled={loading}>
          {loading ? 'Starting…' : 'Take it again'}
        </button>
        {error && <p className="placement-error error-text">{error}</p>}
      </section>
    )
  }

  // phase is 'question' or 'answered'
  return (
    <section className="placement">
      <p className="placement-progress">
        Question {question?.number}, level {question?.level}
      </p>

      <p className="placement-prompt">{question?.prompt}</p>

      <div className="options">
        {question?.options.map((option, index) => (
          <button
            key={index}
            className={optionClass(index)}
            onClick={() => choose(index)}
            disabled={phase === 'answered' || loading}
          >
            <span className="option-letter">{'ABCD'[index]}</span>
            {option}
          </button>
        ))}
      </div>

      {loading && <p className="placement-muted">Checking, and writing the next question…</p>}

      {phase === 'answered' && feedback && (
        <div className={feedback.correct ? 'verdict right' : 'verdict wrong'}>
          <strong>{feedback.correct ? '✓ Correct.' : '✗ Not quite.'}</strong> {feedback.explanation}
        </div>
      )}

      {phase === 'answered' && (
        <button className="btn-primary" onClick={goOn}>
          {next?.status === 'done' ? 'See my level' : 'Next question'}
        </button>
      )}

      {error && <p className="placement-error error-text">{error}</p>}
    </section>
  )
}

export default Placement
