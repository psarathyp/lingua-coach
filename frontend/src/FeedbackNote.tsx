import { useState } from 'react'
import type { Feedback, Mistake, SaveResult } from './types'
import './FeedbackNote.css'

type SaveStatus = 'saving' | SaveResult

type FeedbackNoteProps = {
  feedback?: Feedback
  failed?: boolean
  onSave: (mistake: Mistake, corrected: string) => Promise<SaveResult>
}

function FeedbackNote({ feedback, failed, onSave }: FeedbackNoteProps) {
  // One save status per mistake, keyed by its position in the list.
  const [status, setStatus] = useState<Record<number, SaveStatus>>({})

  if (failed) {
    return <div className="feedback muted">Couldn't check this message.</div>
  }

  if (!feedback) {
    return <div className="feedback muted">Checking…</div>
  }

  if (feedback.is_correct) {
    return <div className="feedback ok">✓ Looks good</div>
  }

  async function handleSave(mistake: Mistake, i: number, corrected: string) {
    setStatus((prev) => ({ ...prev, [i]: 'saving' }))
    const result = await onSave(mistake, corrected)
    setStatus((prev) => ({ ...prev, [i]: result }))
  }

  function renderSave(mistake: Mistake, i: number, corrected: string) {
    const current = status[i]

    if (current === 'saved') return <span className="save-done">✓ Saved</span>
    if (current === 'duplicate') return <span className="save-done">Already in flashcards</span>

    return (
      <button
        type="button"
        className="save"
        disabled={current === 'saving'}
        onClick={() => handleSave(mistake, i, corrected)}
      >
        {current === 'saving' ? 'Saving…' : current === 'error' ? 'Retry' : '+ Flashcard'}
      </button>
    )
  }

  return (
    <div className="feedback fix">
      <div className="corrected">✎ {feedback.corrected}</div>
      <ul>
        {feedback.mistakes.map((mistake, i) => (
          <li key={i}>
            <s>{mistake.original}</s> → <strong>{mistake.correction}</strong>{' '}
            {renderSave(mistake, i, feedback.corrected)}
            <div className="explanation">{mistake.explanation}</div>
          </li>
        ))}
      </ul>
    </div>
  )
}

export default FeedbackNote