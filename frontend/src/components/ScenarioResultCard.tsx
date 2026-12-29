import type { Scenario, ScenarioResult } from '../types'
import './ScenarioResultCard.css'

const LABELS = ['Not yet', 'A start', 'Getting there', 'Good', 'Excellent']

type ScenarioResultCardProps = {
  result: ScenarioResult
  scenario: Scenario
}

function Rating({ name, value }: { name: string; value: number }) {
  return (
    <div className="rating">
      <span className="rating-name">{name}</span>
      <span className="rating-dots" aria-label={`${value} out of 4`}>
        {[1, 2, 3, 4].map((n) => (
          <span key={n} className={n <= value ? 'rating-dot on' : 'rating-dot'} />
        ))}
      </span>
      <span className="rating-label">{LABELS[value]}</span>
    </div>
  )
}

function ScenarioResultCard({ result, scenario }: ScenarioResultCardProps) {
  return (
    <div className="scenario-result">
      <div className="scenario-result-head">
        <strong>{scenario.title}</strong>
      </div>

      <div className="ratings">
        <Rating name={scenario.persuasion ? 'Persuasion' : 'Goal'} value={result.goal_rating} />
        <Rating
          name={scenario.mode === 'formal' ? 'Politeness' : 'Casual tone'}
          value={result.register_rating}
        />
        <Rating name="Language" value={result.language_rating} />
      </div>

      <p className="scenario-summary">{result.summary}</p>

      {result.better_phrases.length > 0 && (
        <>
          <h4>More natural ways to say it</h4>
          <ul>
            {result.better_phrases.map((line, i) => (
              <li key={i}>{line}</li>
            ))}
          </ul>
        </>
      )}

      {result.register_slips.length > 0 && (
        <>
          <h4>{scenario.mode === 'formal' ? 'Too familiar here' : 'Too formal here'}</h4>
          <ul>
            {result.register_slips.map((line, i) => (
              <li key={i}>{line}</li>
            ))}
          </ul>
        </>
      )}
    </div>
  )
}

export default ScenarioResultCard
