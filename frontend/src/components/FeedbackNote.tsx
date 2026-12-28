import { useState } from 'react'
import type { Feedback } from '../types'
import './FeedbackNote.css'

type FeedbackNoteProps = {
  feedback?: Feedback
  failed?: boolean
  saved: boolean
  onSave: () => Promise<boolean>
}

function FeedbackNote({ feedback, failed, saved, onSave }: FeedbackNoteProps) {
  const [saving, setSaving] = useState(false)
  const [saveFailed, setSaveFailed] = useState(false)

  if (failed) {
    return <div className="feedback muted">Couldn't check this message.</div>
  }

  if (!feedback) {
    return <div className="feedback muted">Checking…</div>
  }

  if (feedback.is_correct) {
    return <div className="feedback ok">✓ Looks good</div>
  }

  async function handleSave() {
    setSaving(true)
    setSaveFailed(false)
    const ok = await onSave()
    setSaving(false)
    setSaveFailed(!ok)
  }

  return (
    <div className="feedback fix">
      <div className="corrected">
        ✎ {feedback.corrected}{' '}
        {saved ? (
          <span className="save-done">✓ In flashcards</span>
        ) : (
          <button type="button" className="save" disabled={saving} onClick={handleSave}>
            {saving ? 'Saving…' : saveFailed ? 'Retry' : '+ Flashcard'}
          </button>
        )}
      </div>
      <ul>
        {feedback.mistakes.map((mistake, i) => (
          <li key={i}>
            <s>{mistake.original}</s> → <strong>{mistake.correction}</strong>
            <div className="explanation">{mistake.explanation}</div>
          </li>
        ))}
      </ul>
    </div>
  )
}

export default FeedbackNote
