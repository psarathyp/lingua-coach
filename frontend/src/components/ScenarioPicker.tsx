import { useState } from 'react'
import type { Scenario, ScenarioList, ScenarioMode } from '../types'
import './ScenarioPicker.css'

const CATEGORIES: { id: Scenario['category'] | 'all' | 'persuasion'; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'social', label: 'Social life' },
  { id: 'work', label: 'Work' },
  { id: 'science', label: 'Science' },
  { id: 'art', label: 'Art and culture' },
  { id: 'travel', label: 'Travel' },
  { id: 'persuasion', label: 'Persuasion' },
]

const CATEGORY_NAMES: Record<Scenario['category'], string> = {
  social: 'Social life',
  work: 'Work',
  science: 'Science',
  art: 'Art and culture',
  travel: 'Travel',
}

type ScenarioPickerProps = {
  list: ScenarioList
  onPick: (scenario: Scenario) => void
  onFreeChat: () => void
}

function ScenarioPicker({ list, onPick, onFreeChat }: ScenarioPickerProps) {
  const [mode, setMode] = useState<ScenarioMode>('formal')
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]['id']>('all')
  const french = list.language === 'French'

  // Persuasion scenarios are all with friends, so that filter only shows in friend mode.
  const categories = CATEGORIES.filter((c) => c.id !== 'persuasion' || mode === 'friend')
  const visible = list.scenarios.filter(
    (s) =>
      s.mode === mode &&
      (category === 'all' ||
        (category === 'persuasion' ? s.persuasion : s.category === category)),
  )

  function changeMode(next: ScenarioMode) {
    setMode(next)
    if (next === 'formal' && category === 'persuasion') setCategory('all')
  }

  return (
    <section className="picker">
      <h2 className="picker-title">Who are you talking to?</h2>

      <div className="mode-switch" role="radiogroup" aria-label="Who you're talking to">
        <button
          role="radio"
          aria-checked={mode === 'formal'}
          className={mode === 'formal' ? 'mode formal active' : 'mode formal'}
          onClick={() => changeMode('formal')}
        >
          <strong>Someone you don't know</strong>
          <span>Polite and respectful{french && ', with vous'}</span>
        </button>
        <button
          role="radio"
          aria-checked={mode === 'friend'}
          className={mode === 'friend' ? 'mode friend active' : 'mode friend'}
          onClick={() => changeMode('friend')}
        >
          <strong>A friend</strong>
          <span>Relaxed and casual{french && ', with tu'}</span>
        </button>
      </div>

      <div className="category-chips">
        {categories.map((c) => (
          <button
            key={c.id}
            className={c.id === category ? 'chip active' : 'chip'}
            onClick={() => setCategory(c.id)}
          >
            {c.label}
          </button>
        ))}
      </div>

      <ul className="scenario-grid">
        {visible.map((s) => (
          <li key={s.slug}>
            <button className={`scenario-card cat-${s.category}`} onClick={() => onPick(s)}>
              <span className="scenario-tags">
                <span className="cat-tag">{CATEGORY_NAMES[s.category]}</span>
                {s.persuasion && <span className="persuade-tag">Persuade</span>}
                <span className="level-tag">{s.level}</span>
              </span>
              <span className="scenario-title">{s.title}</span>
              <span className="scenario-goal">{s.goal}</span>
            </button>
          </li>
        ))}
      </ul>

      <p className="free-chat">
        Or{' '}
        <button className="link-button" onClick={onFreeChat}>
          just chat freely
        </button>
        , with no scenario.
      </p>
    </section>
  )
}

export default ScenarioPicker
