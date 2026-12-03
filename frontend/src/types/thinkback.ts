export type StepStatus = 'correct' | 'incorrect' | 'dependent_error' | 'not_evaluated'

export type ConfidenceLevel =
  | 'High confidence'
  | 'Needs confirmation'
  | 'Uncertain handwriting'

export type VerificationSource =
  | 'sympy_verified'
  | 'ai_diagnostic'
  | 'deterministic_demo'

export interface SolutionStep {
  step_number: number
  expression: string
  status: StepStatus
  error_category: string
  explanation: string
  expected_transformation?: string | null
  verification_source: VerificationSource
  handwriting_uncertain?: boolean
  uncertainty_note?: string | null
}

export interface MistakeDetail {
  step_number: number
  student_step: string
  expected_step: string
  exact_error: string
  why_reasoning_is_incorrect: string
  underlying_concept: string
  error_category: string
  visual_breakdown: string[]
  initial_teacher_message: string
}

export interface ProgressiveHints {
  level_1_gentle_nudge: string
  level_2_conceptual_clue: string
  level_3_guided_example: string
  level_4_partial_guidance: string
  level_5_clear_explanation: string
}

export interface ProcessingStage {
  stage: string
  status: 'completed' | 'fallback' | 'skipped'
  detail: string
}

export interface AnalysisResult {
  session_id: string
  mode: 'live_ai' | 'deterministic_demo' | 'manual_sympy'
  topic: string
  question: string
  recognized_attempt: string[]
  steps: SolutionStep[]
  first_incorrect_step?: number | null
  mistake_detail?: MistakeDetail | null
  all_steps_correct: boolean
  thinking_confidence: ConfidenceLevel
  uncertain_expressions: string[]
  sympy_verified: boolean
  verification_note: string
  hints?: ProgressiveHints | null
  full_worked_solution: string[]
  processing_stages: ProcessingStage[]
  scenario_id?: string | null
  question_image_preview?: string | null
  attempt_image_preview?: string | null
}

export type UnderstandingStatus =
  | 'initial'
  | 'exploring'
  | 'confused'
  | 'progressing'
  | 'understood'
  | 'corrected'
  | 'completed'

export type TeachingStrategy =
  | 'socratic_nudge'
  | 'conceptual_clue'
  | 'simpler_example'
  | 'partial_scaffold'
  | 'direct_breakdown'
  | 'verify_and_praise'

export interface LearnerState {
  session_id: string
  current_mistake_step?: number | null
  current_hint_level: number
  failed_attempts: number
  understanding_status: UnderstandingStatus
  teaching_strategy: TeachingStrategy
  concept: string
  mistake_corrected: boolean
  reflection_completed: boolean
  final_reflection?: string | null
  full_solution_unlocked: boolean
  response_history: string[]
}

export interface TutorMessage {
  id?: number
  message_type: 'tutor' | 'student' | 'system'
  message: string
  hint_level: number
  created_at?: string
}

export interface TutorActionResponse {
  session_id: string
  tutor_message: string
  learner_state: LearnerState
  hint_level_used: number
  strategy_used: TeachingStrategy
  adapted_due_to_confusion: boolean
  mistake_resolved: boolean
  prompt_for_reattempt: boolean
  prompt_for_reflection: boolean
  can_reveal_solution: boolean
  verification_method: string
  full_solution_steps?: string[] | null
}

export interface SessionDetail {
  id: string
  analysis: AnalysisResult
  steps: SolutionStep[]
  interactions: TutorMessage[]
  learner_state: LearnerState
  created_at: string
}

export interface SessionSummary {
  id: string
  question: string
  topic: string
  mode: string
  first_incorrect_step?: number | null
  error_category: string
  understanding_status: string
  mistake_corrected: boolean
  created_at: string
}

export interface WeaknessStat {
  error_category: string
  count: number
  resolved_count: number
}

export interface SessionsListResponse {
  sessions: SessionSummary[]
  weakness_tracker: WeaknessStat[]
  total_sessions: number
  resolved_sessions: number
}

export interface SimulatedTurn {
  turn_number: number
  student_message: string
  expected_adaptation: string
  action_type: 'respond' | 'reattempt' | 'reflect'
}

export interface DemoScenarioSummary {
  id: string
  title: string
  topic: string
  difficulty: string
  question: string
  student_attempt_preview: string[]
  error_category: string
  featured: boolean
  has_persona_scripts: boolean
}

export interface DemoScenarioDetail extends DemoScenarioSummary {
  first_incorrect_step: number
  correct_step: string
  conceptual_explanation: string
  quick_learner_script: SimulatedTurn[]
  struggling_learner_script: SimulatedTurn[]
}

export interface HealthResponse {
  status: string
  service: string
  ai_configured: boolean
  gemini_model: string
  demo_mode_ready: boolean
  sympy_ready: boolean
}
