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
