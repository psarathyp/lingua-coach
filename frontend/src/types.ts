export type Mistake = {
  original: string
  correction: string
  explanation: string
}

export type Feedback = {
  is_correct: boolean
  corrected: string
  mistakes: Mistake[]
}

export type Message = {
  id: string
  role: 'user' | 'assistant'
  content: string
  feedback?: Feedback
  feedbackFailed?: boolean
}

export type Card = {
  word: string
  meaning: string
  example: string
}

// Two cards are the same if their fronts match, ignoring capitals and spaces.
export function sameWord(a: string, b: string) {
  return a.trim().toLowerCase() === b.trim().toLowerCase()
}

// ---------- Placement test ----------

export type PlacementQuestion = {
  id: number
  number: number
  level: string
  prompt: string
  options: string[]
}

export type AnswerFeedback = {
  correct: boolean
  correct_index: number
  explanation: string
}

export type PlacementState = {
  test_id: number
  status: 'in_progress' | 'done'
  question: PlacementQuestion | null
  last_answer: AnswerFeedback | null
  result_level: string | null
}

// ---------- Concept practice ----------

export type PracticeConcept = {
  id: number
  slug: string
  name: string
  level: string
  kind: string
  mastery: number
  attempt_count: number
}

export type PracticeOptions = {
  language: string
  level: string
  suggested: PracticeConcept[]
  concepts: PracticeConcept[]
}

export type PracticeResult = {
  rating: number
  rating_label: string
  score: number
  summary: string
  evidence: string[]
  mistakes: string[]
  previous_mastery: number
  mastery: number
}
