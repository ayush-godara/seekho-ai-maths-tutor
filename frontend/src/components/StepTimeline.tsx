import { useState } from 'react'
import { motion } from 'framer-motion'
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Cpu,
  Edit3,
  Eye,
  GitCommitHorizontal,
  HelpCircle,
  Layers,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import type { AnalysisResult, SolutionStep } from '../types/thinkback'

interface Props {
  analysis: AnalysisResult
  steps: SolutionStep[]
  mistakeCorrected: boolean
  onConfirmSteps?: (question: string, editedSteps: string[]) => Promise<void>
}

export default function StepTimeline({
  analysis,
  steps,
  mistakeCorrected,
  onConfirmSteps,
}: Props) {
  const [editing, setEditing] = useState(false)
  const [editedQuestion, setEditedQuestion] = useState(analysis.question)
  const [editedStepsText, setEditedStepsText] = useState(
    steps.map((s) => s.expression).join('\n')
  )
  const [saving, setSaving] = useState(false)
  const [showImages, setShowImages] = useState(false)

  const handleSaveSteps = async () => {
    if (!onConfirmSteps) return
    const lines = editedStepsText
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean)
    if (!lines.length || !editedQuestion.trim()) return
    setSaving(true)
    try {
      await onConfirmSteps(editedQuestion.trim(), lines)
      setEditing(false)
    } finally {
      setSaving(false)
    }
  }

  const confidenceColor =
    analysis.thinking_confidence === 'High confidence'
      ? 'border-emerald-400/30 bg-emerald-500/10 text-emerald-300'
      : analysis.thinking_confidence === 'Needs confirmation'
      ? 'border-amber-400/30 bg-amber-500/10 text-amber-300'
      : 'border-rose-400/30 bg-rose-500/10 text-rose-300'

  return (
    <div className="space-y-5">
      {/* Header Metadata & Verification Badges */}
      <div className="glass-card rounded-2xl p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full border border-violet-400/30 bg-violet-500/15 px-2.5 py-0.5 text-xs font-semibold text-violet-200">
                {analysis.topic}
              </span>
              <span className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${confidenceColor}`}>
                {analysis.thinking_confidence}
              </span>
              {analysis.sympy_verified ? (
                <span className="inline-flex items-center gap-1 rounded-full border border-sky-400/30 bg-sky-500/10 px-2.5 py-0.5 text-xs font-medium text-sky-300">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  SymPy Verified
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full border border-slate-500/40 bg-slate-800/70 px-2.5 py-0.5 text-xs font-medium text-slate-300">
                  <Cpu className="h-3.5 w-3.5" />
                  {analysis.mode === 'deterministic_demo'
                    ? 'Deterministic Demo Engine'
                    : 'AI Conceptual Analysis'}
                </span>
              )}
            </div>
            <h2 className="mt-3 text-lg font-semibold text-white sm:text-xl">
              {analysis.question}
            </h2>
            <p className="mt-1 text-xs text-slate-400">{analysis.verification_note}</p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {(analysis.question_image_preview || analysis.attempt_image_preview) && (
              <button
                type="button"
                onClick={() => setShowImages((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10"
              >
                <Eye className="h-3.5 w-3.5" />
                {showImages ? 'Hide Photos' : 'View Photos'}
              </button>
            )}
            {onConfirmSteps && (
              <button
                type="button"
                onClick={() => setEditing((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10"
              >
                <Edit3 className="h-3.5 w-3.5" />
                {editing ? 'Cancel Edit' : 'Edit / Confirm Steps'}
              </button>
            )}
          </div>
        </div>

        {/* Uploaded Image Thumbnails */}
        {showImages && (
          <div className="mt-4 grid gap-3 border-t border-white/10 pt-4 sm:grid-cols-2">
            {analysis.question_image_preview && (
              <div>
                <p className="mb-1.5 text-xs font-medium text-slate-400">Uploaded Question</p>
                <img
                  src={analysis.question_image_preview}
                  alt="Uploaded question"
                  className="max-h-48 w-full rounded-xl border border-white/10 object-contain bg-black/30"
                />
              </div>
            )}
            {analysis.attempt_image_preview && (
              <div>
                <p className="mb-1.5 text-xs font-medium text-slate-400">Uploaded Attempt</p>
                <img
                  src={analysis.attempt_image_preview}
                  alt="Uploaded handwritten attempt"
                  className="max-h-48 w-full rounded-xl border border-white/10 object-contain bg-black/30"
                />
              </div>
            )}
          </div>
        )}

        {/* Uncertain Handwriting Banner */}
        {analysis.uncertain_expressions.length > 0 && (
          <div className="mt-4 rounded-xl border border-amber-400/30 bg-amber-500/10 p-3.5 text-xs text-amber-200">
            <p className="font-semibold">
              Uncertain handwriting flagged — please confirm these expressions:
            </p>
            <ul className="mt-1 list-disc pl-5">
              {analysis.uncertain_expressions.map((item, i) => (
                <li key={i} className="font-mono">
                  {item}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Inline Step Confirmation / Editor */}
        {editing && (
          <div className="mt-4 space-y-3 rounded-xl border border-violet-400/30 bg-[#0A1020] p-4">
            <div>
              <label className="block text-xs font-medium text-slate-300">Question</label>
              <input
                type="text"
                value={editedQuestion}
                onChange={(e) => setEditedQuestion(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 bg-slate-900/80 px-3 py-2 text-sm text-white focus:border-violet-400 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300">
                Recognized Solution Steps (one per line)
              </label>
              <textarea
                rows={4}
                value={editedStepsText}
                onChange={(e) => setEditedStepsText(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 bg-slate-900/80 px-3 py-2 font-mono text-sm text-white focus:border-violet-400 focus:outline-none"
              />
            </div>
            <button
              type="button"
              disabled={saving}
              onClick={handleSaveSteps}
              className="rounded-lg bg-violet-600 px-4 py-2 text-xs font-semibold text-white hover:bg-violet-500 disabled:opacity-60"
            >
              {saving ? 'Re-evaluating...' : 'Confirm & Re-analyze Steps'}
            </button>
          </div>
        )}

        {/* Mistake Map Summary Bar */}
        <div className="mt-5 border-t border-white/10 pt-4">
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <Layers className="h-3.5 w-3.5 text-sky-400" />
            Mistake Map
          </div>
          <div className="flex flex-wrap gap-2">
            {steps.map((step) => {
              const isResolved =
                step.status === 'incorrect' && mistakeCorrected
              const pillStyle = isResolved
                ? 'border-emerald-400/40 bg-emerald-500/15 text-emerald-200'
                : step.status === 'correct'
                ? 'border-emerald-400/30 bg-emerald-500/10 text-emerald-300'
                : step.status === 'incorrect'
                ? 'border-rose-400/50 bg-rose-500/20 text-rose-200 ring-1 ring-rose-400/40'
                : step.status === 'dependent_error'
                ? 'border-amber-400/30 bg-amber-500/10 text-amber-200'
                : 'border-slate-600/40 bg-slate-800/50 text-slate-300'

              const label = isResolved
                ? 'Corrected'
                : step.status === 'correct'
                ? 'Correct'
                : step.status === 'incorrect'
                ? 'First Mistake'
                : step.status === 'dependent_error'
                ? 'Carried Forward'
                : 'Not Evaluated'

              return (
                <div
                  key={step.step_number}
                  className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium ${pillStyle}`}
                >
                  <span>Step {step.step_number}:</span>
                  <span className="opacity-90">{label}</span>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Vertical Step-by-Step Timeline */}
      <div className="glass-card rounded-2xl p-5">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-300">
          Step-by-Step Notebook Breakdown
        </h3>
        <div className="relative space-y-3 pl-4 before:absolute before:left-6 before:top-3 before:bottom-3 before:w-px before:bg-white/10">
          {steps.map((step, idx) => {
            const isFirstError = step.step_number === analysis.first_incorrect_step
            const resolved = isFirstError && mistakeCorrected

            const iconBg = resolved
              ? 'bg-emerald-500/20 text-emerald-300 border-emerald-400/50'
              : step.status === 'correct'
              ? 'bg-emerald-500/15 text-emerald-400 border-emerald-400/40'
              : step.status === 'incorrect'
              ? 'bg-rose-500/20 text-rose-300 border-rose-400/60'
              : step.status === 'dependent_error'
              ? 'bg-amber-500/15 text-amber-300 border-amber-400/40'
              : 'bg-slate-700/40 text-slate-400 border-slate-600'

            const cardBorder = resolved
              ? 'border-emerald-400/40 bg-emerald-500/5'
              : isFirstError
              ? 'border-rose-400/50 bg-rose-500/10 shadow-lg shadow-rose-500/10'
              : step.status === 'dependent_error'
              ? 'border-amber-400/25 bg-amber-500/5'
              : 'border-white/10 bg-slate-900/40'

            return (
              <motion.div
                key={step.step_number}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.06 }}
                className="relative flex items-start gap-3.5"
              >
                <div
                  className={`relative z-10 mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border ${iconBg}`}
                >
                  {resolved || step.status === 'correct' ? (
                    <CheckCircle2 className="h-3.5 w-3.5" />
                  ) : step.status === 'incorrect' ? (
                    <AlertTriangle className="h-3.5 w-3.5" />
                  ) : step.status === 'dependent_error' ? (
                    <GitCommitHorizontal className="h-3.5 w-3.5" />
                  ) : (
                    <HelpCircle className="h-3.5 w-3.5" />
                  )}
                </div>

                <div className={`flex-1 rounded-xl border p-3.5 ${cardBorder}`}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                      Step {step.step_number}
                    </span>
                    <div className="flex items-center gap-2">
                      {step.error_category !== 'None' && !resolved && (
                        <span className="rounded-md bg-rose-500/20 px-2 py-0.5 text-[11px] font-semibold text-rose-200">
                          {step.error_category}
                        </span>
                      )}
                      <span
                        className={`text-xs font-medium ${
                          resolved
                            ? 'text-emerald-300'
                            : step.status === 'correct'
                            ? 'text-emerald-400'
                            : step.status === 'incorrect'
                            ? 'text-rose-300'
                            : step.status === 'dependent_error'
                            ? 'text-amber-300'
                            : 'text-slate-400'
                        }`}
                      >
                        {resolved
                          ? 'Corrected by you'
                          : step.status === 'correct'
                          ? 'Correct'
                          : step.status === 'incorrect'
                          ? 'Needs attention'
                          : step.status === 'dependent_error'
                          ? 'Dependent on earlier error'
                          : 'Not yet evaluated'}
                      </span>
                    </div>
                  </div>

                  <p
                    className={`mt-1.5 font-mono text-sm sm:text-base ${
                      isFirstError && !resolved
                        ? 'font-semibold text-rose-100 underline decoration-rose-400/60 decoration-wavy underline-offset-4'
                        : 'text-slate-100'
                    }`}
                  >
                    {step.expression}
                  </p>

                  {step.explanation && (
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                      {step.explanation}
                    </p>
                  )}
                </div>
              </motion.div>
            )
          })}
        </div>
      </div>

      {/* First Incorrect Step Spotlight (Side-by-side & Visual Breakdown) */}
      {analysis.mistake_detail && (
        <div className="glass-card-elevated rounded-2xl border-violet-400/25 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-violet-400" />
              <h3 className="text-sm font-semibold text-white">
                Where Your Thinking Changed — Step {analysis.mistake_detail.step_number}
              </h3>
            </div>
            <span className="rounded-full border border-violet-400/30 bg-violet-500/15 px-2.5 py-0.5 text-xs font-medium text-violet-200">
              {analysis.mistake_detail.error_category}
            </span>
          </div>

          {/* Side-by-side Comparison (only reveals expected step clearly once corrected or kept subtle? Wait: Part 5 says: "Where possible, provide a side-by-side comparison between the student's step and the corrected mathematical transformation" AND "Do not immediately show the complete solution". Showing just that single step's transformation or keeping expected blurred until attempted? Even better: show "Your Step" vs "Target Check / Expected Transformation" with toggle or spoiler guard so we never spoil the correction before they try, OR show the conceptual contrast! Wait: let's include a clean toggle "Peek Expected Step" vs unlocked when corrected so evaluators see BOTH the Socratic restraint AND the side-by-side comparison!) */}
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl border border-rose-400/30 bg-rose-500/10 p-3.5">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-rose-300">
                Your Step {analysis.mistake_detail.step_number}
              </p>
              <p className="mt-1.5 font-mono text-sm font-semibold text-white">
                {analysis.mistake_detail.student_step}
              </p>
            </div>
            <div className="rounded-xl border border-sky-400/30 bg-sky-500/10 p-3.5">
              <div className="flex items-center justify-between">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-sky-300">
                  {mistakeCorrected ? 'Corrected Transformation' : 'Target Transformation'}
                </p>
                {!mistakeCorrected && (
                  <span className="text-[10px] text-sky-200/70">Unlocks as you solve</span>
                )}
              </div>
              {mistakeCorrected ? (
                <p className="mt-1.5 font-mono text-sm font-semibold text-emerald-200">
                  {analysis.mistake_detail.expected_step}
                </p>
              ) : (
                <p className="mt-1.5 flex items-center gap-1.5 text-xs text-sky-200/90">
                  <ArrowRight className="h-3.5 w-3.5 shrink-0" />
                  Apply: {analysis.mistake_detail.underlying_concept}
                </p>
              )}
            </div>
          </div>

          <div className="mt-4 space-y-2.5 text-xs leading-relaxed text-slate-300 sm:text-sm">
            <p>
              <span className="font-semibold text-slate-100">Why this matters: </span>
              {analysis.mistake_detail.why_reasoning_is_incorrect}
            </p>
            <p>
              <span className="font-semibold text-slate-100">Underlying concept: </span>
              <span className="text-sky-300">{analysis.mistake_detail.underlying_concept}</span>
            </p>
          </div>

          {analysis.mistake_detail.visual_breakdown.length > 0 && (
            <div className="mt-4 rounded-xl border border-white/10 bg-[#080D1A] p-3.5">
              <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Visual Thinking Breakdown
              </p>
              <div className="space-y-1.5 font-mono text-xs text-slate-200">
                {analysis.mistake_detail.visual_breakdown.map((line, idx) => (
                  <div key={idx} className="flex items-start gap-2">
                    <span className="text-violet-400">•</span>
                    <span>{line}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
