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

// ---------- Learn tab ----------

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

export type ConceptDetail = {
  id: number
  slug: string
  level: string
  kind: string
  name: string
  description: string
  examples: { text: string; translation: string }[]
}

export type LessonExercise = {
  prompt: string
  options: string[]
  correct_index: number
  explanation: string
}

export type ExerciseResult = {
  previous_mastery: number
  mastery: number
}

// ---------- Conversation scenarios ----------

export type ScenarioMode = 'formal' | 'friend'

export type Scenario = {
  slug: string
  title: string
  category: 'social' | 'work' | 'science' | 'art' | 'travel'
  mode: ScenarioMode
  level: string
  persuasion: boolean
  setting: string
  ai_role: string
  learner_role: string
  goal: string
  custom: boolean // made from the learner's own topic
}

export type ScenarioList = {
  language: string
  level: string
  scenarios: Scenario[]
}

export type ScenarioResult = {
  goal_rating: number
  register_rating: number
  language_rating: number
  summary: string
  better_phrases: string[]
  register_slips: string[]
}

// ---------- Exam practice (TEF Canada oral, section A) ----------

export type ExamAd = {
  kind: string
  title: string
  body: string
  organisation: string
}

export type ExamMode = 'type' | 'speak'

export type ExamStart = {
  session_id: number
  ad: ExamAd
  opening: string
  mode: ExamMode
  time_limit_seconds: number | null
}

export type ExamResult = {
  mode: ExamMode
  time_limit_seconds: number | null
  question_count: number
  questions_asked: string[]
  question_variety: number
  politeness: number
  interaction: number
  language: number
  estimated_level: string
  missed_information: string[]
  better_questions: string[]
  summary: string
  hidden_facts: string[]
}
