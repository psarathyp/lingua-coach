import { useState } from 'react'
import type { FormEvent } from 'react'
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
  onCreated: (scenario: Scenario) => void
  onDeleted: (slug: string) => void
}

function ScenarioPicker({ list, onPick, onFreeChat, onCreated, onDeleted }: ScenarioPickerProps) {
  const [mode, setMode] = useState<ScenarioMode>('formal')
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]['id']>('all')
  const [topic, setTopic] = useState('')
  const [persuasion, setPersuasion] = useState(false)
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState<string | null>(null)
  const french = list.language === 'French'
  const own = list.scenarios.filter((s) => s.custom && s.mode === mode)

  async function createFromTopic(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (topic.trim().length < 5 || creating) return
    setCreating(true)
    setCreateError(null)
    try {
      const response = await fetch('/api/scenarios/custom', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic: topic.trim(), mode, persuasion }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(typeof data.detail === 'string' ? data.detail : `Server answered ${response.status}`)
      }
      setTopic('')
      setPersuasion(false)
      onCreated(data as Scenario)
      onPick(data as Scenario) // go straight into the conversation
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setCreating(false)
    }
  }

  async function remove(scenario: Scenario) {
    const id = scenario.slug.replace('custom-', '')
    const response = await fetch(`/api/scenarios/custom/${id}`, { method: 'DELETE' })
    if (response.ok || response.status === 404) onDeleted(scenario.slug)
  }

  // Persuasion scenarios are all with friends, so that filter only shows in friend mode.
  const categories = CATEGORIES.filter((c) => c.id !== 'persuasion' || mode === 'friend')
  const visible = list.scenarios.filter(
    (s) =>
      !s.custom &&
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

      <form className="own-topic" onSubmit={createFromTopic}>
        <label htmlFor="own-topic-text" className="own-topic-label">
          Or describe your own situation
        </label>
        <textarea
          id="own-topic-text"
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          maxLength={300}
          rows={2}
          placeholder={
            mode === 'formal'
              ? 'For example: returning a faulty laptop to the shop, or asking my landlord to fix the heating'
              : 'For example: planning a surprise party for another friend, or choosing a series to watch tonight'
          }
          disabled={creating}
        />
        <div className="own-topic-row">
          <label className="own-topic-check">
            <input
              type="checkbox"
              checked={persuasion}
              onChange={(e) => setPersuasion(e.target.checked)}
              disabled={creating}
            />
            {mode === 'formal' ? 'I need to convince them of something' : 'My friend will need convincing'}
          </label>
          <button type="submit" className="btn-primary" disabled={creating || topic.trim().length < 5}>
            {creating ? 'Setting the scene…' : 'Create and start'}
          </button>
        </div>
        {createError && <p className="error-text">{createError}</p>}
      </form>

      {own.length > 0 && (
        <>
          <h3 className="picker-subtitle">Your situations</h3>
          <ul className="scenario-grid">
            {own.map((s) => (
              <li key={s.slug} className="own-card">
                <button className={`scenario-card cat-${s.category}`} onClick={() => onPick(s)}>
                  <span className="scenario-tags">
                    <span className="cat-tag">{CATEGORY_NAMES[s.category]}</span>
                    {s.persuasion && <span className="persuade-tag">Persuade</span>}
                    <span className="level-tag">{s.level}</span>
                  </span>
                  <span className="scenario-title">{s.title}</span>
                  <span className="scenario-goal">{s.goal}</span>
                </button>
                <button className="remove" onClick={() => remove(s)} aria-label={`Remove ${s.title}`}>
                  Remove
                </button>
              </li>
            ))}
          </ul>
          <h3 className="picker-subtitle">Ready-made situations</h3>
        </>
      )}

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
