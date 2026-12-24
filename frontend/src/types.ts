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

export type SaveResult = 'saved' | 'duplicate' | 'error'