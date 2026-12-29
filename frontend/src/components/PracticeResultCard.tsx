import type { PracticeResult } from '../types'
import './PracticeResultCard.css'

type PracticeResultCardProps = {
  result: PracticeResult
  conceptName: string
}

function percent(value: number) {
  return `${Math.round(value * 100)}%`
}

function PracticeResultCard({ result, conceptName }: PracticeResultCardProps) {
  const change = result.mastery - result.previous_mastery

  return (
    <div className="result-card">
      <div className="result-head">
        <span className="result-rating">{result.rating}/4</span>
        <div>
          <strong>{result.rating_label}</strong>
          <div className="result-concept">{conceptName}</div>
        </div>
      </div>

      <p className="result-summary">{result.summary}</p>

      {result.evidence.length > 0 && (
        <>
          <div className="result-label">Where you used it</div>
          <ul>
            {result.evidence.map((line, i) => (
              <li key={i}>
                <mark>{line}</mark>
              </li>
            ))}
          </ul>
        </>
      )}

      {result.mistakes.length > 0 && (
        <>
          <div className="result-label">To work on</div>
          <ul>
            {result.mistakes.map((line, i) => (
              <li key={i}>{line}</li>
            ))}
          </ul>
        </>
      )}

      <div className="result-mastery">
        Mastery: {percent(result.previous_mastery)} → <strong>{percent(result.mastery)}</strong>{' '}
        <span className={change >= 0 ? 'up' : 'down'}>
          ({change >= 0 ? '+' : '−'}
          {percent(Math.abs(change))})
        </span>
      </div>
    </div>
  )
}

export default PracticeResultCard
