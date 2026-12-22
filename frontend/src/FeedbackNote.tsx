import type { Feedback } from './types'
import './FeedbackNote.css'

type FeedbackNoteProps = {
  feedback?: Feedback
  failed?: boolean
}

function FeedbackNote({ feedback, failed }: FeedbackNoteProps) {
  if (failed) {
    return <div className="feedback muted">Couldn't check this message.</div>
  }

  if (!feedback) {
    return <div className="feedback muted">Checking…</div>
  }

  if (feedback.is_correct) {
    return <div className="feedback ok">✓ Looks good</div>
  }

  return (
    <div className="feedback fix">
      <div className="corrected">✎ {feedback.corrected}</div>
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