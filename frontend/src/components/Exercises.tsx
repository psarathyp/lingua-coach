import { useEffect, useRef, useState } from 'react'
import type { ExerciseResult, LessonExercise } from '../types'
import './Exercises.css'

type ExercisesProps = {
  conceptId: number
  conceptName: string
  onDone: () => void // back to the lesson
  onMasteryChanged: () => void // so the topic list can refresh its percentages
}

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

function Exercises({ conceptId, conceptName, onDone, onMasteryChanged }: ExercisesProps) {
  const [exercises, setExercises] = useState<LessonExercise[]>([])
  const [current, setCurrent] = useState(0)
  const [chosen, setChosen] = useState<number | null>(null)
  const [correct, setCorrect] = useState(0)
  const [errors, setErrors] = useState<string[]>([])
  const [result, setResult] = useState<ExerciseResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [round, setRound] = useState(0) // bumping this fetches a new set
  const fetchedRound = useRef<number | null>(null)

  useEffect(() => {
    if (fetchedRound.current === round) return // StrictMode runs effects twice in development
    fetchedRound.current = round
    setLoading(true)
    setError(null)
    postJson<LessonExercise[]>(`/api/learn/concepts/${conceptId}/exercises`)
      .then((set) => {
        setExercises(set)
        setCurrent(0)
        setChosen(null)
        setCorrect(0)
        setErrors([])
        setResult(null)
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false))
  }, [conceptId, round])

  const exercise = exercises[current]
  const answered = chosen !== null
  const last = current === exercises.length - 1

  function choose(index: number) {
    if (answered || !exercise) return
    setChosen(index)
    if (index === exercise.correct_index) {
      setCorrect((n) => n + 1)
    } else {
      setErrors((list) => [...list, `${exercise.options[index]} → ${exercise.options[exercise.correct_index]}`])
    }
  }

  async function next() {
    if (!last) {
      setCurrent(current + 1)
      setChosen(null)
      return
    }
    try {
      const saved = await postJson<ExerciseResult>(`/api/learn/concepts/${conceptId}/result`, {
        correct,
        total: exercises.length,
        errors,
      })
      setResult(saved)
      onMasteryChanged()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    }
  }

  function optionClass(index: number) {
    if (!answered || !exercise) return 'option'
    if (index === exercise.correct_index) return 'option right'
    if (index === chosen) return 'option wrong'
    return 'option'
  }

  if (loading) {
    return <p className="exercises-muted">Writing five exercises on {conceptName}…</p>
  }

  if (error) {
    return (
      <div className="exercises">
        <p className="error-text">{error}</p>
        <button className="btn-quiet" onClick={onDone}>
          Back to the lesson
        </button>
      </div>
    )
  }

  if (result) {
    const change = Math.round((result.mastery - result.previous_mastery) * 100)
    return (
      <div className="exercises exercises-done">
        <h3>
          {correct} of {exercises.length} correct
        </h3>
        <p>
          Mastery of {conceptName}: {Math.round(result.previous_mastery * 100)}% →{' '}
          <strong>{Math.round(result.mastery * 100)}%</strong>{' '}
          <span className={change >= 0 ? 'up' : 'down'}>
            ({change >= 0 ? '+' : '−'}
            {Math.abs(change)}%)
          </span>
        </p>
        <div className="exercises-actions">
          <button className="btn-primary" onClick={() => setRound(round + 1)}>
            Five more
          </button>
          <button className="btn-quiet" onClick={onDone}>
            Back to the lesson
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="exercises">
      <div className="exercise-progress" aria-label={`Exercise ${current + 1} of ${exercises.length}`}>
        {exercises.map((_, i) => (
          <span key={i} className={i < current ? 'dot done' : i === current ? 'dot now' : 'dot'} />
        ))}
      </div>

      <p className="exercise-prompt">{exercise.prompt}</p>

      <div className="options">
        {exercise.options.map((option, index) => (
          <button
            key={index}
            className={optionClass(index)}
            onClick={() => choose(index)}
            disabled={answered}
          >
            <span className="option-letter">{'ABCD'[index]}</span>
            {option}
          </button>
        ))}
      </div>

      {answered && (
        <>
          <div className={chosen === exercise.correct_index ? 'verdict right' : 'verdict wrong'}>
            <strong>{chosen === exercise.correct_index ? '✓ Correct.' : '✗ Not quite.'}</strong>{' '}
            {exercise.explanation}
          </div>
          <button className="btn-primary exercise-next" onClick={next}>
            {last ? 'See my score' : 'Next exercise'}
          </button>
        </>
      )}
    </div>
  )
}

export default Exercises
