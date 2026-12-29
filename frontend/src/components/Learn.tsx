import { useEffect, useState } from 'react'
import Exercises from './Exercises'
import type { ConceptDetail, PracticeOptions } from '../types'
import './Learn.css'

const LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2']

const KIND_LABELS: Record<string, string> = {
  grammar: 'Grammar',
  vocabulary: 'Vocabulary',
  function: 'Everyday phrases',
}

function Learn() {
  const [options, setOptions] = useState<PracticeOptions | null>(null)
  const [refresh, setRefresh] = useState(0) // bump to reload mastery after exercises
  const [level, setLevel] = useState<string | null>(null)
  const [conceptId, setConceptId] = useState<number | null>(null)
  const [lesson, setLesson] = useState<ConceptDetail | null>(null)
  const [practising, setPractising] = useState(false)
  const [shown, setShown] = useState<Set<number>>(new Set()) // translations revealed
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetch('/api/practice/options')
      .then((response) => {
        if (!response.ok) throw new Error(`Server answered ${response.status}`)
        return response.json()
      })
      .then((data: PracticeOptions) => {
        setOptions(data)
        setLevel((current) => current ?? data.level) // start on the learner's own level
      })
      .catch((err: Error) => setError(err.message))
  }, [refresh])

  useEffect(() => {
    if (conceptId === null) {
      setLesson(null)
      return
    }
    fetch(`/api/concepts/${conceptId}`)
      .then((response) => response.json())
      .then((data: ConceptDetail) => setLesson(data))
      .catch(() => setError("Couldn't load this lesson."))
  }, [conceptId])

  function openConcept(id: number) {
    setConceptId(id)
    setPractising(false)
    setShown(new Set())
  }

  function toggleTranslation(index: number) {
    setShown((prev) => {
      const next = new Set(prev)
      if (next.has(index)) next.delete(index)
      else next.add(index)
      return next
    })
  }

  if (error) return <p className="error-text">{error}</p>
  if (!options || !level) return <p className="learn-muted">Loading lessons…</p>

  const concepts = options.concepts.filter((c) => c.level === level)
  const summary = options.concepts.find((c) => c.id === conceptId)

  // ---------- A lesson (and its exercises) ----------
  if (conceptId !== null) {
    return (
      <section className="learn">
        <button className="learn-back" onClick={() => setConceptId(null)}>
          ← All {level} topics
        </button>

        {!lesson ? (
          <p className="learn-muted">Loading the lesson…</p>
        ) : (
          <article className="lesson">
            <header className="lesson-head">
              <span className={`kind-tag kind-${lesson.kind}`}>{KIND_LABELS[lesson.kind]}</span>
              <h2>{lesson.name}</h2>
              <p className="lesson-level">
                Level {lesson.level}
                {summary && summary.attempt_count > 0 &&
                  `, ${Math.round(summary.mastery * 100)}% mastered`}
              </p>
            </header>

            {practising ? (
              <Exercises
                conceptId={lesson.id}
                conceptName={lesson.name}
                onDone={() => setPractising(false)}
                onMasteryChanged={() => setRefresh((n) => n + 1)}
              />
            ) : (
              <>
                <p className="lesson-description">{lesson.description}</p>

                <h3 className="lesson-subhead">Examples</h3>
                <p className="learn-muted">Read each one and guess the meaning, then click to check.</p>
                <ul className="examples">
                  {lesson.examples.map((example, i) => (
                    <li key={i}>
                      <button className="lesson-example" onClick={() => toggleTranslation(i)}>
                        <span className="lesson-example-text">{example.text}</span>
                        <span className={shown.has(i) ? 'lesson-example-translation' : 'lesson-example-translation hidden'}>
                          {shown.has(i) ? example.translation : 'Show the translation'}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>

                <button className="btn-primary" onClick={() => setPractising(true)}>
                  Practise with five exercises
                </button>
              </>
            )}
          </article>
        )}
      </section>
    )
  }

  // ---------- The list of topics for a level ----------
  return (
    <section className="learn">
      <div className="level-picker" role="tablist" aria-label="Level">
        {LEVELS.map((l) => (
          <button
            key={l}
            role="tab"
            aria-selected={l === level}
            className={l === level ? 'level-chip active' : 'level-chip'}
            onClick={() => setLevel(l)}
          >
            {l}
            {l === options.level && <span className="yours">your level</span>}
          </button>
        ))}
      </div>

      {concepts.length === 0 ? (
        <p className="learn-muted">No topics at {level} yet.</p>
      ) : (
        <ul className="topics">
          {concepts.map((c) => (
            <li key={c.id}>
              <button className="topic" onClick={() => openConcept(c.id)}>
                <span className={`kind-tag kind-${c.kind}`}>{KIND_LABELS[c.kind]}</span>
                <span className="topic-name">{c.name}</span>
                <span className="mastery" title={`${Math.round(c.mastery * 100)}% mastered`}>
                  <span className="mastery-bar">
                    <span style={{ width: `${Math.round(c.mastery * 100)}%` }} />
                  </span>
                  <span className="mastery-number">{Math.round(c.mastery * 100)}%</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

export default Learn
