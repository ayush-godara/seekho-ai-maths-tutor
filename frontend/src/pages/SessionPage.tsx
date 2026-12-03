import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowLeft, AlertCircle } from 'lucide-react'
import StepTimeline from '../components/StepTimeline'
import SocraticTutorPanel from '../components/SocraticTutorPanel'
import { confirmSteps, getSession } from '../services/api'
import type { LearnerState, SessionDetail, TutorMessage } from '../types/thinkback'

export default function SessionPage() {
  const { sessionId } = useParams<{ sessionId: string }>()
  const [searchParams] = useSearchParams()
  const personaParam = searchParams.get('persona')
  const initialPersona =
    personaParam === 'quick_learner' || personaParam === 'struggling_learner'
      ? personaParam
      : null

  const [session, setSession] = useState<SessionDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!sessionId) return
    setLoading(true)
    setError(null)
    getSession(sessionId)
      .then((data) => setSession(data))
      .catch((err) => setError(err instanceof Error ? err.message : 'Session not found.'))
      .finally(() => setLoading(false))
  }, [sessionId])

  const handleStateUpdated = (
    nextState: LearnerState,
    newMessages: TutorMessage[]
  ) => {
    setSession((prev) => {
      if (!prev) return prev
      return {
        ...prev,
        learner_state: nextState,
        interactions: [...prev.interactions, ...newMessages],
      }
    })
  }

  const handleConfirmSteps = async (question: string, editedSteps: string[]) => {
    if (!session) return
    const updated = await confirmSteps(session.id, question, editedSteps)
    setSession(updated)
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="glass-card h-96 animate-pulse rounded-2xl lg:col-span-7" />
          <div className="glass-card h-96 animate-pulse rounded-2xl lg:col-span-5" />
        </div>
      </div>
    )
  }

  if (error || !session) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <div className="glass-card rounded-2xl p-8">
          <AlertCircle className="mx-auto h-10 w-10 text-rose-400" />
          <h2 className="mt-3 text-xl font-bold text-white">Session Unavailable</h2>
          <p className="mt-1 text-sm text-slate-400">{error ?? 'Could not load this session.'}</p>
          <Link
            to="/workspace"
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-violet-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-violet-500"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Workspace
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-7xl px-4 pb-20 pt-6 sm:px-6 lg:px-8">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/workspace"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-300 hover:text-white sm:text-sm"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Workspace
        </Link>
        <span className="font-mono text-xs text-slate-500">Session ID: {session.id}</span>
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <StepTimeline
            analysis={session.analysis}
            steps={session.steps}
            mistakeCorrected={session.learner_state.mistake_corrected}
            onConfirmSteps={handleConfirmSteps}
          />
        </div>
        <div className="lg:sticky lg:top-20 lg:col-span-5">
          <SocraticTutorPanel
            analysis={session.analysis}
            interactions={session.interactions}
            learnerState={session.learner_state}
            initialPersona={initialPersona}
            onStateUpdated={handleStateUpdated}
          />
        </div>
      </div>
    </div>
  )
}
