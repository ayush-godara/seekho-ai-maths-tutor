import type {
  AnalysisResult,
  DemoScenarioDetail,
  DemoScenarioSummary,
  HealthResponse,
  SessionDetail,
  SessionsListResponse,
  TutorActionResponse,
} from '../types/thinkback'

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let message = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (data?.detail) {
        message = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
      }
    } catch {
      // keep default status text
    }
    throw new Error(message)
  }
  return res.json() as Promise<T>
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch('/api/health')
  return handleResponse<HealthResponse>(res)
}

export async function analyzeAttempt(payload: {
  questionImage?: File | null
  attemptImage?: File | null
  questionText?: string
  attemptSteps?: string
  studentExplanation?: string
}): Promise<AnalysisResult> {
  const form = new FormData()
  if (payload.questionImage) form.append('question_image', payload.questionImage)
  if (payload.attemptImage) form.append('attempt_image', payload.attemptImage)
  if (payload.questionText?.trim()) form.append('question_text', payload.questionText.trim())
  if (payload.attemptSteps?.trim()) form.append('attempt_steps', payload.attemptSteps.trim())
  if (payload.studentExplanation?.trim()) {
    form.append('student_explanation', payload.studentExplanation.trim())
  }

  const res = await fetch('/api/analyze', {
    method: 'POST',
    body: form,
  })
  return handleResponse<AnalysisResult>(res)
}

export async function confirmSteps(
  sessionId: string,
  question: string,
  steps: string[]
): Promise<SessionDetail> {
  const res = await fetch('/api/analyze/confirm-steps', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, question, steps }),
  })
  return handleResponse<SessionDetail>(res)
}

export async function requestHint(
  sessionId: string,
  options?: { requestedLevel?: number; preferSimpler?: boolean }
): Promise<TutorActionResponse> {
  const res = await fetch('/api/tutor/hint', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      requested_level: options?.requestedLevel ?? null,
      prefer_simpler: options?.preferSimpler ?? false,
    }),
  })
  return handleResponse<TutorActionResponse>(res)
}

export async function respondToTutor(
  sessionId: string,
  studentMessage: string
): Promise<TutorActionResponse> {
  const res = await fetch('/api/tutor/respond', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, student_message: studentMessage }),
  })
  return handleResponse<TutorActionResponse>(res)
}

export async function reattemptStep(
  sessionId: string,
  correctedStep: string
): Promise<TutorActionResponse> {
  const res = await fetch('/api/tutor/reattempt', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, corrected_step: correctedStep }),
  })
  return handleResponse<TutorActionResponse>(res)
}

export async function submitReflection(
  sessionId: string,
  reflection: string
): Promise<TutorActionResponse> {
  const res = await fetch('/api/tutor/reflect', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, reflection }),
  })
  return handleResponse<TutorActionResponse>(res)
}

export async function revealSolution(sessionId: string): Promise<TutorActionResponse> {
  const res = await fetch('/api/tutor/reveal-solution', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, confirm_reveal: true }),
  })
  return handleResponse<TutorActionResponse>(res)
}

export async function listSessions(): Promise<SessionsListResponse> {
  const res = await fetch('/api/sessions')
  return handleResponse<SessionsListResponse>(res)
}

export async function getSession(sessionId: string): Promise<SessionDetail> {
  const res = await fetch(`/api/sessions/${encodeURIComponent(sessionId)}`)
  return handleResponse<SessionDetail>(res)
}

export async function listDemoScenarios(): Promise<DemoScenarioSummary[]> {
  const res = await fetch('/api/demo/scenarios')
  return handleResponse<DemoScenarioSummary[]>(res)
}

export async function getDemoScenario(scenarioId: string): Promise<DemoScenarioDetail> {
  const res = await fetch(`/api/demo/scenarios/${encodeURIComponent(scenarioId)}`)
  return handleResponse<DemoScenarioDetail>(res)
}

export async function startDemoSession(
  scenarioId: string,
  persona?: 'quick_learner' | 'struggling_learner'
): Promise<SessionDetail> {
  const res = await fetch('/api/demo/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ scenario_id: scenarioId, persona: persona ?? null }),
  })
  return handleResponse<SessionDetail>(res)
}
