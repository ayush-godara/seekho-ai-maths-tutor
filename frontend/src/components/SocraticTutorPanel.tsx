import { useEffect, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import {
  Bot,
  CheckCircle2,
  Eye,
  HelpCircle,
  Lightbulb,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  User,
  Zap,
} from 'lucide-react'
import type {
  AnalysisResult,
  DemoScenarioDetail,
  LearnerState,
  SimulatedTurn,
  TutorActionResponse,
  TutorMessage,
} from '../types/thinkback'
import {
  getDemoScenario,
  reattemptStep,
  requestHint,
  respondToTutor,
  revealSolution,
  submitReflection,
} from '../services/api'

interface Props {
  analysis: AnalysisResult
  interactions: TutorMessage[]
  learnerState: LearnerState
  initialPersona?: 'quick_learner' | 'struggling_learner' | null
  onStateUpdated: (
    nextState: LearnerState,
    newMessages: TutorMessage[],
    revealedSolution?: string[] | null
  ) => void
}

const HINT_LABELS = [
  '1. Gentle Nudge',
  '2. Conceptual Clue',
  '3. Guided Example',
  '4. Partial Scaffold',
  '5. Clear Explanation',
]

const STRATEGY_LABELS: Record<string, string> = {
  socratic_nudge: 'Socratic Questioning',
  conceptual_clue: 'Conceptual Clue',
  simpler_example: 'Adapted: Simpler Example',
  partial_scaffold: 'Adapted: Partial Scaffold',
  direct_breakdown: 'Direct Breakdown',
  verify_and_praise: 'Mastery Confirmed',
}

function renderFormattedMessage(text: string) {
  const parts = text.split(/(`[^`]+`|\*[^*]+\*)/g)
  return parts.map((part, idx) => {
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      return (
        <code
          key={idx}
          className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-[0.9em] text-sky-200"
        >
          {part.slice(1, -1)}
        </code>
      )
    }
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
      return (
        <em key={idx} className="italic text-violet-200">
          {part.slice(1, -1)}
        </em>
      )
    }
    return <span key={idx}>{part}</span>
  })
}

export default function SocraticTutorPanel({
  analysis,
  interactions,
  learnerState,
  initialPersona = null,
  onStateUpdated,
}: Props) {
  const [input, setInput] = useState('')
  const [reattemptInput, setReattemptInput] = useState('')
  const [reflectionInput, setReflectionInput] = useState('')
  const [showReattemptBox, setShowReattemptBox] = useState(false)
  const [busy, setBusy] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [revealedSolution, setRevealedSolution] = useState<string[] | null>(
    learnerState.full_solution_unlocked && analysis.full_worked_solution.length
      ? analysis.full_worked_solution
      : null
  )

  // Demo Persona Simulator state
  const [scenarioDetail, setScenarioDetail] = useState<DemoScenarioDetail | null>(null)
  const [activePersona, setActivePersona] = useState<'quick_learner' | 'struggling_learner' | null>(
    initialPersona
  )
  const [personaTurnIdx, setPersonaTurnIdx] = useState(0)

  const chatEndRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [interactions.length, showReattemptBox, learnerState.mistake_corrected])

  useEffect(() => {
    if (!analysis.scenario_id) return
    getDemoScenario(analysis.scenario_id)
      .then((detail) => setScenarioDetail(detail))
      .catch(() => setScenarioDetail(null))
  }, [analysis.scenario_id])

  const applyActionResult = (
    studentDisplayMsg: string | null,
    res: TutorActionResponse
  ) => {
    const additions: TutorMessage[] = []
    if (studentDisplayMsg) {
      additions.push({
        message_type: 'student',
        message: studentDisplayMsg,
        hint_level: res.hint_level_used,
      })
    }
    additions.push({
      message_type: 'tutor',
      message: res.tutor_message,
      hint_level: res.hint_level_used,
    })

    if (res.prompt_for_reattempt) {
      setShowReattemptBox(true)
    }
    if (res.full_solution_steps && res.full_solution_steps.length > 0) {
      setRevealedSolution(res.full_solution_steps)
    }
    onStateUpdated(res.learner_state, additions, res.full_solution_steps)
  }

  const handleSendMessage = async (msgText?: string) => {
    const text = (msgText ?? input).trim()
    if (!text || busy) return
    setBusy(true)
    setErrorMsg(null)
    try {
      const res = await respondToTutor(analysis.session_id, text)
      if (!msgText) setInput('')
      applyActionResult(text, res)
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to send response.')
    } finally {
      setBusy(false)
    }
  }

  const handleRequestHint = async (preferSimpler = false) => {
    if (busy) return
    setBusy(true)
    setErrorMsg(null)
    try {
      const res = await requestHint(analysis.session_id, { preferSimpler })
      applyActionResult(
        preferSimpler ? 'Can I get a simpler explanation?' : 'Could I get another hint?',
        res
      )
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Could not fetch hint.')
    } finally {
      setBusy(false)
    }
  }

  const handleReattemptSubmit = async (stepText?: string) => {
    const text = (stepText ?? reattemptInput).trim()
    if (!text || busy) return
    setBusy(true)
    setErrorMsg(null)
    try {
      const res = await reattemptStep(analysis.session_id, text)
      if (!stepText) setReattemptInput('')
      applyActionResult(`[Step Retry] ${text}`, res)
      if (res.mistake_resolved) {
        setShowReattemptBox(false)
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Could not verify step retry.')
    } finally {
      setBusy(false)
    }
  }

  const handleReflectionSubmit = async (refText?: string) => {
    const text = (refText ?? reflectionInput).trim()
    if (!text || busy) return
    setBusy(true)
    setErrorMsg(null)
    try {
      const res = await submitReflection(analysis.session_id, text)
      if (!refText) setReflectionInput('')
      applyActionResult(`[Reflection] ${text}`, res)
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to save reflection.')
    } finally {
      setBusy(false)
    }
  }

  const handleRevealSolution = async () => {
    if (busy) return
    setBusy(true)
    setErrorMsg(null)
    try {
      const res = await revealSolution(analysis.session_id)
      applyActionResult(null, res)
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Could not reveal solution.')
    } finally {
      setBusy(false)
    }
  }

  // Execute the next turn of the selected student persona against the real backend state machine
  const currentPersonaTurns: SimulatedTurn[] =
    scenarioDetail && activePersona
      ? activePersona === 'quick_learner'
        ? scenarioDetail.quick_learner_script
        : scenarioDetail.struggling_learner_script
      : []

  const runNextPersonaTurn = async () => {
    if (busy || personaTurnIdx >= currentPersonaTurns.length) return
    const turn = currentPersonaTurns[personaTurnIdx]
    setPersonaTurnIdx((i) => i + 1)
    if (turn.action_type === 'respond') {
      await handleSendMessage(turn.student_message)
    } else if (turn.action_type === 'reattempt') {
      await handleReattemptSubmit(turn.student_message)
    } else if (turn.action_type === 'reflect') {
      await handleReflectionSubmit(turn.student_message)
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Hint Progression & Adaptive Learner State Bar */}
      <div className="glass-card rounded-2xl p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-violet-400" />
            <span className="text-sm font-semibold text-white">Adaptive Socratic Tutor</span>
          </div>
          <span
            className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${
              learnerState.understanding_status === 'confused'
                ? 'border-amber-400/40 bg-amber-500/15 text-amber-200'
                : learnerState.mistake_corrected || learnerState.understanding_status === 'completed'
                ? 'border-emerald-400/40 bg-emerald-500/15 text-emerald-200'
                : 'border-sky-400/30 bg-sky-500/10 text-sky-200'
            }`}
          >
            {STRATEGY_LABELS[learnerState.teaching_strategy] ?? learnerState.teaching_strategy}
          </span>
        </div>

        {/* 5-Stage Hint Level Progress */}
        <div className="mt-3">
          <div className="mb-1.5 flex items-center justify-between text-[11px] text-slate-400">
            <span>Hint Progression: Level {learnerState.current_hint_level} of 5</span>
            <span>Failed attempts: {learnerState.failed_attempts}</span>
          </div>
          <div className="grid grid-cols-5 gap-1.5">
            {HINT_LABELS.map((label, idx) => {
              const lvl = idx + 1
              const active = lvl <= learnerState.current_hint_level
              const current = lvl === learnerState.current_hint_level
              return (
                <div
                  key={label}
                  title={label}
                  className={`rounded-md px-1.5 py-1 text-center text-[10px] font-medium transition-all ${
                    current
                      ? 'bg-violet-600 text-white ring-1 ring-violet-300/50'
                      : active
                      ? 'bg-violet-500/25 text-violet-200'
                      : 'bg-slate-800/70 text-slate-500'
                  }`}
                >
                  L{lvl}
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Dual Persona Interactive Simulator (for Demo Scenarios) */}
      {scenarioDetail && (
        <div className="glass-card rounded-2xl border-sky-400/25 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-sky-300">
                <Sparkles className="h-3.5 w-3.5" />
                Live Persona Simulator
              </p>
              <p className="mt-0.5 text-xs text-slate-400">
                Step through real API calls to watch the state machine adapt to Student 1 vs Student 2.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => {
                  setActivePersona('quick_learner')
                  setPersonaTurnIdx(0)
                }}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                  activePersona === 'quick_learner'
                    ? 'bg-emerald-600 text-white'
                    : 'border border-white/10 bg-white/5 text-slate-200 hover:bg-white/10'
                }`}
              >
                <Zap className="h-3.5 w-3.5" />
                Student 1: Quick Learner
              </button>
              <button
                type="button"
                onClick={() => {
                  setActivePersona('struggling_learner')
                  setPersonaTurnIdx(0)
                }}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                  activePersona === 'struggling_learner'
                    ? 'bg-amber-600 text-white'
                    : 'border border-white/10 bg-white/5 text-slate-200 hover:bg-white/10'
                }`}
              >
                <HelpCircle className="h-3.5 w-3.5" />
                Student 2: Struggling
              </button>
            </div>
          </div>

          {activePersona && (
            <div className="mt-3 rounded-xl border border-white/10 bg-[#080E1C] p-3">
              {personaTurnIdx < currentPersonaTurns.length ? (
                <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                  <div className="text-xs">
                    <span className="font-semibold text-violet-300">
                      Next Turn ({personaTurnIdx + 1}/{currentPersonaTurns.length}):{' '}
                    </span>
                    <span className="text-slate-200">
                      "{currentPersonaTurns[personaTurnIdx].student_message}"
                    </span>
                    <p className="mt-0.5 text-[11px] text-slate-400">
                      Expected adaptation: {currentPersonaTurns[personaTurnIdx].expected_adaptation}
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={runNextPersonaTurn}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-gradient-to-r from-violet-600 to-sky-600 px-3 py-2 text-xs font-semibold text-white hover:from-violet-500 hover:to-sky-500 disabled:opacity-60"
                  >
                    <Play className="h-3.5 w-3.5" />
                    Send Turn
                  </button>
                </div>
              ) : (
                <p className="flex items-center gap-1.5 text-xs font-medium text-emerald-300">
                  <CheckCircle2 className="h-4 w-4" />
                  {activePersona === 'quick_learner'
                    ? 'Quick Learner journey complete!'
                    : 'Struggling Learner adaptive journey complete!'}
                </p>
              )}
            </div>
          )}
        </div>
      )}

      {/* Conversation Transcript */}
      <div className="glass-card flex flex-col rounded-2xl p-4">
        <div className="max-h-[400px] space-y-3 overflow-y-auto pr-1">
          {interactions.map((msg, i) => {
            const isTutor = msg.message_type === 'tutor'
            return (
              <motion.div
                key={msg.id ?? `msg-${i}`}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex gap-2.5 ${isTutor ? 'justify-start' : 'justify-end'}`}
              >
                {isTutor && (
                  <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-violet-500/20 text-violet-300 ring-1 ring-violet-400/30">
                    <Bot className="h-4 w-4" />
                  </div>
                )}
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
                    isTutor
                      ? 'border border-white/10 bg-slate-900/80 text-slate-100'
                      : 'bg-gradient-to-r from-violet-600 to-indigo-600 text-white'
                  }`}
                >
                  <p className="whitespace-pre-line">{renderFormattedMessage(msg.message)}</p>
                </div>
                {!isTutor && (
                  <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-sky-500/20 text-sky-300 ring-1 ring-sky-400/30">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </motion.div>
            )
          })}
          <div ref={chatEndRef} />
        </div>

        {/* Inline Error Message */}
        {errorMsg && (
          <div className="mt-3 rounded-lg border border-rose-400/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
            {errorMsg}
          </div>
        )}

        {/* Retry Incorrect Step Box */}
        {!learnerState.mistake_corrected && analysis.mistake_detail && showReattemptBox && (
          <div className="mt-3 rounded-xl border border-emerald-400/30 bg-emerald-500/10 p-3">
            <label className="block text-xs font-semibold text-emerald-200">
              Retry Step {analysis.mistake_detail.step_number} (Verified by SymPy where applicable)
            </label>
            <div className="mt-2 flex gap-2">
              <input
                type="text"
                value={reattemptInput}
                onChange={(e) => setReattemptInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleReattemptSubmit()
                }}
                placeholder={`Type corrected Step ${analysis.mistake_detail.step_number}...`}
                className="flex-1 rounded-lg border border-white/15 bg-slate-950/70 px-3 py-2 font-mono text-sm text-white placeholder:text-slate-500 focus:border-emerald-400 focus:outline-none"
              />
              <button
                type="button"
                disabled={busy || !reattemptInput.trim()}
                onClick={() => handleReattemptSubmit()}
                className="rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
              >
                Check Step
              </button>
            </div>
          </div>
        )}

        {/* Final Reflection Box */}
        {learnerState.mistake_corrected && !learnerState.reflection_completed && (
          <div className="mt-3 rounded-xl border border-violet-400/35 bg-violet-500/10 p-3.5">
            <label className="block text-xs font-semibold text-violet-200">
              Final Reflection: What did you learn from your mistake?
            </label>
            <div className="mt-2 flex gap-2">
              <input
                type="text"
                value={reflectionInput}
                onChange={(e) => setReflectionInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleReflectionSubmit()
                }}
                placeholder="Explain the key rule in your own words..."
                className="flex-1 rounded-lg border border-white/15 bg-slate-950/70 px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-violet-400 focus:outline-none"
              />
              <button
                type="button"
                disabled={busy || reflectionInput.trim().length < 3}
                onClick={() => handleReflectionSubmit()}
                className="rounded-lg bg-violet-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-violet-500 disabled:opacity-50"
              >
                Save Reflection
              </button>
            </div>
          </div>
        )}

        {/* Completed Session Banner */}
        {learnerState.reflection_completed && (
          <div className="mt-3 rounded-xl border border-emerald-400/35 bg-emerald-500/10 p-3 text-xs text-emerald-200">
            <p className="font-semibold">Session Completed & Saved to Learning History</p>
            {learnerState.final_reflection && (
              <p className="mt-1 text-slate-300">
                Your takeaway: "{learnerState.final_reflection}"
              </p>
            )}
          </div>
        )}

        {/* Action Chips */}
        {!analysis.all_steps_correct && (
          <div className="mt-3 flex flex-wrap gap-2">
            {!learnerState.mistake_corrected && (
              <>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => handleRequestHint(false)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10 disabled:opacity-50"
                >
                  <Lightbulb className="h-3.5 w-3.5 text-amber-300" />
                  Another Hint
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => handleRequestHint(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10 disabled:opacity-50"
                >
                  <HelpCircle className="h-3.5 w-3.5 text-sky-300" />
                  Simpler Explanation
                </button>
                <button
                  type="button"
                  onClick={() => setShowReattemptBox((v) => !v)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/30 bg-emerald-500/10 px-2.5 py-1.5 text-xs font-medium text-emerald-200 hover:bg-emerald-500/20"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Retry Step {analysis.first_incorrect_step}
                </button>
              </>
            )}

            {analysis.full_worked_solution.length > 0 && !revealedSolution && (
              <button
                type="button"
                disabled={busy}
                onClick={handleRevealSolution}
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-white/10 disabled:opacity-50"
              >
                <Eye className="h-3.5 w-3.5" />
                Reveal Full Solution
              </button>
            )}
          </div>
        )}

        {/* Student Chat Input */}
        <div className="mt-3 flex gap-2 border-t border-white/10 pt-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleSendMessage()
            }}
            placeholder="Share your reasoning or ask why a step works..."
            aria-label="Reply to ThinkBack AI tutor"
            className="flex-1 rounded-xl border border-white/15 bg-slate-950/70 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-violet-400 focus:outline-none"
          />
          <button
            type="button"
            disabled={busy || !input.trim()}
            onClick={() => handleSendMessage()}
            aria-label="Send message"
            className="inline-flex items-center justify-center rounded-xl bg-gradient-to-r from-violet-600 to-sky-600 px-4 py-2.5 text-sm font-semibold text-white shadow-md shadow-violet-500/20 hover:from-violet-500 hover:to-sky-500 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Gated Full Worked Solution Card */}
      {revealedSolution && (
        <div className="glass-card rounded-2xl border-emerald-400/25 p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
            Complete Worked Solution (Unlocked After Guided Attempt)
          </h4>
          <ol className="mt-2.5 space-y-1.5 font-mono text-xs text-slate-200 sm:text-sm">
            {revealedSolution.map((line, idx) => (
              <li key={idx} className="rounded-lg bg-slate-900/70 px-3 py-1.5">
                {line}
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  )
}
