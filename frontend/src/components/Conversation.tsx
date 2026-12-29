import { useEffect, useState } from 'react'
import type { ComponentProps } from 'react'
import Chat from './Chat'
import ScenarioPicker from './ScenarioPicker'
import type { ScenarioList } from '../types'

type ChatOwnProps = ComponentProps<typeof Chat>

type ConversationProps = Omit<ChatOwnProps, 'scenario' | 'scenarioLanguage' | 'onChangeScenario'> & {
  scenarioSlug: string | null
  onScenarioChange: (slug: string | null) => void
  inChat: boolean
  setInChat: (value: boolean) => void
}

// The Conversation tab: first pick a scenario (or free chat), then talk.
function Conversation({ scenarioSlug, onScenarioChange, inChat, setInChat, ...chat }: ConversationProps) {
  const [list, setList] = useState<ScenarioList | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetch('/api/scenarios')
      .then((response) => {
        if (!response.ok) throw new Error(`Server answered ${response.status}`)
        return response.json()
      })
      .then((data: ScenarioList) => setList(data))
      .catch((err: Error) => setError(err.message))
  }, [])

  function begin(slug: string | null) {
    chat.setMessages([])
    chat.setResult(null)
    onScenarioChange(slug)
    setInChat(true)
  }

  if (error) return <p className="error-text">Couldn't load the scenarios: {error}</p>
  if (!list) return <p>Loading scenarios…</p>

  if (!inChat) {
    return (
      <ScenarioPicker
        list={list}
        onPick={(s) => begin(s.slug)}
        onFreeChat={() => begin(null)}
        onCreated={(s) => setList({ ...list, scenarios: [s, ...list.scenarios] })}
        onDeleted={(slug) =>
          setList({ ...list, scenarios: list.scenarios.filter((s) => s.slug !== slug) })
        }
      />
    )
  }

  const scenario = list.scenarios.find((s) => s.slug === scenarioSlug) ?? null
  return (
    <Chat
      {...chat}
      scenario={scenario}
      scenarioLanguage={list.language}
      onChangeScenario={() => setInChat(false)}
    />
  )
}

export default Conversation
