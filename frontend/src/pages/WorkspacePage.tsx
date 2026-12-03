import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  Camera,
  CheckCircle2,
  FileImage,
  HelpCircle,
  Loader2,
  Sparkles,
  Trash2,
  UploadCloud,
  Zap,
} from 'lucide-react'
import CameraModal from '../components/CameraModal'
import {
  analyzeAttempt,
  fetchHealth,
  listDemoScenarios,
  startDemoSession,
} from '../services/api'
import type { DemoScenarioSummary, HealthResponse } from '../types/thinkback'

const PROCESSING_STEPS = [
  'Reading your question',
  'Understanding your handwriting',
  'Breaking down your solution',
  'Checking mathematical steps',
  'Finding where your thinking changed',
]

export default function WorkspacePage() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const activeTab = searchParams.get('tab') === 'demo' ? 'demo' : 'upload'

  // Upload Panel A: Question
  const [questionImage, setQuestionImage] = useState<File | null>(null)
  const [questionPreview, setQuestionPreview] = useState<string | null>(null)
  const [questionText, setQuestionText] = useState('')

  // Upload Panel B: Attempt
  const [attemptImage, setAttemptImage] = useState<File | null>(null)
  const [attemptPreview, setAttemptPreview] = useState<string | null>(null)
  const [attemptSteps, setAttemptSteps] = useState('')
  const [studentExplanation, setStudentExplanation] = useState('')

  // Processing & status
  const [analyzing, setAnalyzing] = useState(false)
  const [activeStageIdx, setActiveStageIdx] = useState(0)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  // Demo Scenarios & Health
  const [scenarios, setScenarios] = useState<DemoScenarioSummary[]>([])
  const [loadingDemos, setLoadingDemos] = useState(true)
  const [launchingId, setLaunchingId] = useState<string | null>(null)
  const [health, setHealth] = useState<HealthResponse | null>(null)

  const qInputRef = useRef<HTMLInputElement | null>(null)
  const aInputRef = useRef<HTMLInputElement | null>(null)
  const [cameraTarget, setCameraTarget] = useState<'question' | 'attempt' | null>(null)

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth(null))
    listDemoScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([]))
      .finally(() => setLoadingDemos(false))
  }, [])

  const handleFileSelect = (
    file: File | undefined,
    kind: 'question' | 'attempt'
  ) => {
    if (!file) return
    setErrorMsg(null)
    const allowed = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp']
    if (file.type && !allowed.includes(file.type.toLowerCase())) {
      setErrorMsg('Unsupported file type. Please upload a JPEG, PNG, or WEBP image.')
      return
    }
    const url = URL.createObjectURL(file)
    if (kind === 'question') {
      if (questionPreview) URL.revokeObjectURL(questionPreview)
      setQuestionImage(file)
      setQuestionPreview(url)
    } else {
      if (attemptPreview) URL.revokeObjectURL(attemptPreview)
      setAttemptImage(file)
      setAttemptPreview(url)
    }
  }

  const clearImage = (kind: 'question' | 'attempt') => {
    if (kind === 'question') {
      if (questionPreview) URL.revokeObjectURL(questionPreview)
      setQuestionImage(null)
      setQuestionPreview(null)
      if (qInputRef.current) qInputRef.current.value = ''
    } else {
      if (attemptPreview) URL.revokeObjectURL(attemptPreview)
      setAttemptImage(null)
      setAttemptPreview(null)
      if (aInputRef.current) aInputRef.current.value = ''
    }
  }

  const canAnalyze =
    (Boolean(questionImage) || Boolean(questionText.trim())) &&
    (Boolean(attemptImage) || Boolean(attemptSteps.trim()))

  const handleAnalyze = async () => {
    if (!canAnalyze || analyzing) return
    setAnalyzing(true)
    setErrorMsg(null)
    setActiveStageIdx(0)

    const timer = window.setInterval(() => {
      setActiveStageIdx((prev) => (prev < PROCESSING_STEPS.length - 1 ? prev + 1 : prev))
    }, 550)

    try {
      const result = await analyzeAttempt({
        questionImage,
        attemptImage,
        questionText,
        attemptSteps,
        studentExplanation,
      })
      window.clearInterval(timer)
      setActiveStageIdx(PROCESSING_STEPS.length - 1)
      navigate(`/session/${result.session_id}`)
    } catch (err) {
      window.clearInterval(timer)
      setErrorMsg(err instanceof Error ? err.message : 'Analysis failed.')
      setAnalyzing(false)
    }
  }

  const fillSampleAlgebra = () => {
    setQuestionText('Solve for x: 2(x + 3) = 14')
    setAttemptSteps('2(x + 3) = 14\n2x + 3 = 14\n2x = 11\nx = 5.5')
    setStudentExplanation('I tried to expand the bracket first and then solve for x.')
    setErrorMsg(null)
  }

  const handleLaunchDemo = async (
    scenarioId: string,
    persona?: 'quick_learner' | 'struggling_learner'
  ) => {
    setLaunchingId(scenarioId)
    try {
      const detail = await startDemoSession(scenarioId, persona)
      const query = persona ? `?persona=${persona}` : ''
      navigate(`/session/${detail.id}${query}`)
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to start demo scenario.')
      setLaunchingId(null)
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 pb-20 pt-8 sm:px-6 lg:px-8">
      {/* Workspace Header & Mode Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white sm:text-3xl">Learning Workspace</h1>
          <p className="mt-1 text-sm text-slate-400">
            Upload your question & handwritten solution, or explore verified Class 10 demo scenarios.
          </p>
        </div>

        <div className="inline-flex rounded-xl border border-white/10 bg-slate-900/70 p-1">
          <button
            type="button"
            onClick={() => setSearchParams({})}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition-colors sm:text-sm ${
              activeTab === 'upload'
                ? 'bg-violet-600 text-white shadow'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            Upload & Analyze
          </button>
          <button
            type="button"
            onClick={() => setSearchParams({ tab: 'demo' })}
            className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-xs font-semibold transition-colors sm:text-sm ${
              activeTab === 'demo'
                ? 'bg-sky-600 text-white shadow'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" />
            Demo Scenarios ({scenarios.length || 8})
          </button>
        </div>
      </div>

      {/* Mode Notice Banner when no Gemini API key is configured */}
      {health && !health.ai_configured && activeTab === 'upload' && (
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-sky-400/25 bg-sky-500/10 px-4 py-3 text-xs text-sky-200 sm:text-sm">
          <div>
            <span className="font-semibold">Demo & SymPy Mode Active: </span>
            No <code className="rounded bg-white/10 px-1 py-0.5 font-mono text-[0.9em]">GEMINI_API_KEY</code> is configured on the server. Typed equations are verified live with
            SymPy, or you can launch our 8 verified Class 10 demo scenarios without an API key.
          </div>
          <button
            type="button"
            onClick={() => setSearchParams({ tab: 'demo' })}
            className="shrink-0 rounded-lg border border-sky-300/30 bg-sky-500/20 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500/30"
          >
            Open Demo Scenarios
          </button>
        </div>
      )}

      {activeTab === 'upload' ? (
        <div className="mt-6 space-y-6">
          {/* Two Upload Panels */}
          <div className="grid gap-6 lg:grid-cols-2">
            {/* PANEL A — MATH QUESTION */}
            <div className="glass-card flex flex-col rounded-2xl p-5 sm:p-6">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-violet-300">
                    Panel A
                  </span>
                  <h2 className="text-lg font-semibold text-white">Math Question</h2>
                </div>
                <BookOpen className="h-5 w-5 text-violet-400" />
              </div>
              <p className="mt-1 text-xs text-slate-400">
                Upload a clear photo of the textbook/exam question (JPEG, PNG, WEBP) or type it below.
              </p>

              {/* Dropzone */}
              <div
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault()
                  handleFileSelect(e.dataTransfer.files?.[0], 'question')
                }}
                className="mt-4 flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-white/15 bg-[#080E1B] p-5 text-center transition-colors hover:border-violet-400/50"
              >
                {questionPreview ? (
                  <div className="w-full space-y-3">
                    <img
                      src={questionPreview}
                      alt="Question preview"
                      className="mx-auto max-h-48 rounded-lg border border-white/10 object-contain"
                    />
                    <div className="flex flex-wrap items-center justify-center gap-2">
                      <button
                        type="button"
                        onClick={() => qInputRef.current?.click()}
                        className="rounded-lg border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10"
                      >
                        Replace from Device
                      </button>
                      <button
                        type="button"
                        onClick={() => setCameraTarget('question')}
                        className="inline-flex items-center gap-1 rounded-lg border border-violet-400/35 bg-violet-500/15 px-3 py-1.5 text-xs font-medium text-violet-200 hover:bg-violet-500/25"
                      >
                        <Camera className="h-3.5 w-3.5" />
                        Retake Photo
                      </button>
                      <button
                        type="button"
                        onClick={() => clearImage('question')}
                        className="inline-flex items-center gap-1 rounded-lg border border-rose-400/30 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-200 hover:bg-rose-500/20"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Remove
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <UploadCloud className="h-8 w-8 text-violet-400" />
                    <p className="mt-2 text-sm font-medium text-slate-200">
                      Drag & drop question photo here
                    </p>
                    <p className="mt-0.5 text-xs text-slate-500">PNG, JPG or WEBP up to 10 MB</p>
                    <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
                      <button
                        type="button"
                        onClick={() => qInputRef.current?.click()}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/5 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-white/10"
                      >
                        <UploadCloud className="h-3.5 w-3.5" />
                        Upload from Device
                      </button>
                      <button
                        type="button"
                        onClick={() => setCameraTarget('question')}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-violet-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-violet-500"
                      >
                        <Camera className="h-3.5 w-3.5" />
                        Click Photo
                      </button>
                    </div>
                  </>
                )}
                <input
                  ref={qInputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  aria-label="Upload math question image"
                  onChange={(e) => handleFileSelect(e.target.files?.[0], 'question')}
                  className="hidden"
                />
              </div>

              <div className="mt-4">
                <div className="flex items-center justify-between">
                  <label htmlFor="question-text" className="text-xs font-medium text-slate-300">
                    Or type the question manually
                  </label>
                  <button
                    type="button"
                    onClick={fillSampleAlgebra}
                    className="text-xs font-medium text-sky-400 hover:text-sky-300"
                  >
                    Fill sample equation
                  </button>
                </div>
                <textarea
                  id="question-text"
                  rows={3}
                  value={questionText}
                  onChange={(e) => setQuestionText(e.target.value)}
                  placeholder="e.g., Solve for x: 2(x + 3) = 14"
                  className="mt-1.5 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-violet-400 focus:outline-none"
                />
              </div>
            </div>

            {/* PANEL B — MY ATTEMPT */}
            <div className="glass-card flex flex-col rounded-2xl p-5 sm:p-6">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-sky-300">
                    Panel B
                  </span>
                  <h2 className="text-lg font-semibold text-white">My Attempt</h2>
                </div>
                <FileImage className="h-5 w-5 text-sky-400" />
              </div>
              <p className="mt-1 text-xs text-slate-400">
                Upload a photo of your handwritten notebook steps, or enter each line you wrote.
              </p>

              {/* Dropzone */}
              <div
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault()
                  handleFileSelect(e.dataTransfer.files?.[0], 'attempt')
                }}
                className="mt-4 flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-white/15 bg-[#080E1B] p-5 text-center transition-colors hover:border-sky-400/50"
              >
                {attemptPreview ? (
                  <div className="w-full space-y-3">
                    <img
                      src={attemptPreview}
                      alt="Handwritten attempt preview"
                      className="mx-auto max-h-48 rounded-lg border border-white/10 object-contain"
                    />
                    <div className="flex flex-wrap items-center justify-center gap-2">
                      <button
                        type="button"
                        onClick={() => aInputRef.current?.click()}
                        className="rounded-lg border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10"
                      >
                        Replace from Device
                      </button>
                      <button
                        type="button"
                        onClick={() => setCameraTarget('attempt')}
                        className="inline-flex items-center gap-1 rounded-lg border border-sky-400/35 bg-sky-500/15 px-3 py-1.5 text-xs font-medium text-sky-200 hover:bg-sky-500/25"
                      >
                        <Camera className="h-3.5 w-3.5" />
                        Retake Photo
                      </button>
                      <button
                        type="button"
                        onClick={() => clearImage('attempt')}
                        className="inline-flex items-center gap-1 rounded-lg border border-rose-400/30 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-200 hover:bg-rose-500/20"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Remove
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <UploadCloud className="h-8 w-8 text-sky-400" />
                    <p className="mt-2 text-sm font-medium text-slate-200">
                      Drag & drop handwritten attempt photo
                    </p>
                    <p className="mt-0.5 text-xs text-slate-500">
                      Tip: Keep notebook lighting bright and steps on separate lines
                    </p>
                    <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
                      <button
                        type="button"
                        onClick={() => aInputRef.current?.click()}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/5 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-white/10"
                      >
                        <UploadCloud className="h-3.5 w-3.5" />
                        Upload from Device
                      </button>
                      <button
                        type="button"
                        onClick={() => setCameraTarget('attempt')}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-sky-500"
                      >
                        <Camera className="h-3.5 w-3.5" />
                        Click Photo
                      </button>
                    </div>
                  </>
                )}
                <input
                  ref={aInputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  aria-label="Upload handwritten attempt image"
                  onChange={(e) => handleFileSelect(e.target.files?.[0], 'attempt')}
                  className="hidden"
                />
              </div>

              <div className="mt-4 space-y-3">
                <div>
                  <label htmlFor="attempt-steps" className="text-xs font-medium text-slate-300">
                    Or enter your solution steps (one step per line)
                  </label>
                  <textarea
                    id="attempt-steps"
                    rows={3}
                    value={attemptSteps}
                    onChange={(e) => setAttemptSteps(e.target.value)}
                    placeholder={'2(x + 3) = 14\n2x + 3 = 14\n2x = 11\nx = 5.5'}
                    className="mt-1.5 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3.5 py-2 font-mono text-sm text-white placeholder:text-slate-500 focus:border-sky-400 focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="student-note" className="text-xs font-medium text-slate-300">
                    Explain your thinking (optional)
                  </label>
                  <input
                    id="student-note"
                    type="text"
                    value={studentExplanation}
                    onChange={(e) => setStudentExplanation(e.target.value)}
                    placeholder="e.g., I multiplied 2 with x and moved 3 to the other side."
                    className="mt-1 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3.5 py-2 text-sm text-white placeholder:text-slate-500 focus:border-sky-400 focus:outline-none"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Error Banner */}
          {errorMsg && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-2xl border border-rose-400/40 bg-rose-500/10 p-4 text-sm text-rose-200"
            >
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
              <div>
                <p className="font-semibold">Unable to analyze yet</p>
                <p className="mt-0.5 text-xs leading-relaxed text-rose-200/90 sm:text-sm">
                  {errorMsg}
                </p>
              </div>
            </div>
          )}

          {/* Processing Sequence */}
          {analyzing && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card-elevated rounded-2xl border-violet-400/30 p-5"
            >
              <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
                Diagnostic Pipeline Running
              </p>
              <div className="mt-3 grid gap-2.5 sm:grid-cols-5">
                {PROCESSING_STEPS.map((label, idx) => {
                  const done = idx < activeStageIdx
                  const current = idx === activeStageIdx
                  return (
                    <div
                      key={label}
                      className={`flex items-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-medium transition-all ${
                        done
                          ? 'border-emerald-400/35 bg-emerald-500/10 text-emerald-200'
                          : current
                          ? 'border-violet-400/50 bg-violet-500/20 text-white'
                          : 'border-white/10 bg-slate-900/50 text-slate-500'
                      }`}
                    >
                      {done ? (
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                      ) : current ? (
                        <Loader2 className="h-4 w-4 shrink-0 animate-spin text-violet-300" />
                      ) : (
                        <span className="h-2 w-2 shrink-0 rounded-full bg-slate-600" />
                      )}
                      <span>{label}</span>
                    </div>
                  )
                })}
              </div>
            </motion.div>
          )}

          {/* Analyze CTA */}
          <div className="flex flex-wrap items-center justify-between gap-4">
            <p className="text-xs text-slate-400">
              Provide both a question (image or text) and an attempted solution to begin.
            </p>
            <button
              type="button"
              disabled={!canAnalyze || analyzing}
              onClick={handleAnalyze}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-sky-600 px-7 py-3.5 text-sm font-semibold text-white shadow-lg shadow-violet-600/25 transition-all hover:from-violet-500 hover:to-sky-500 disabled:cursor-not-allowed disabled:opacity-45"
            >
              {analyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Analyzing Thinking...
                </>
              ) : (
                <>
                  Analyze My Thinking
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </div>
        </div>
      ) : (
        /* DEMO SCENARIOS GRID */
        <div className="mt-6 space-y-5">
          <div className="rounded-2xl border border-sky-400/25 bg-sky-500/10 p-4 text-xs text-sky-100 sm:text-sm">
            <span className="font-semibold">Deterministic Demo Mode: </span>
            Experience all 8 Class 10 Mathematics topics with real SymPy verification and our live
            Adaptive Tutoring State Machine — no API key required. Launch any scenario directly as{' '}
            <strong>Student 1 (Quick Learner)</strong> or{' '}
            <strong>Student 2 (Struggling Learner)</strong>.
          </div>

          {loadingDemos ? (
            <div className="grid gap-4 md:grid-cols-2">
              {[1, 2, 3, 4].map((n) => (
                <div key={n} className="glass-card h-48 animate-pulse rounded-2xl p-5" />
              ))}
            </div>
          ) : (
            <div className="grid gap-5 md:grid-cols-2">
              {scenarios.map((sc) => (
                <div
                  key={sc.id}
                  className={`glass-card flex flex-col justify-between rounded-2xl p-5 transition-all hover:border-violet-400/40 ${
                    sc.featured ? 'ring-1 ring-violet-400/40' : ''
                  }`}
                >
                  <div>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="rounded-full border border-violet-400/30 bg-violet-500/15 px-2.5 py-0.5 text-xs font-semibold text-violet-200">
                          {sc.topic}
                        </span>
                        {sc.featured && (
                          <span className="rounded-full bg-sky-500/20 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-300">
                            Featured
                          </span>
                        )}
                      </div>
                      <span className="rounded-md bg-rose-500/15 px-2 py-0.5 text-[11px] font-medium text-rose-200">
                        {sc.error_category}
                      </span>
                    </div>

                    <h3 className="mt-3 text-base font-semibold text-white">{sc.title}</h3>
                    <p className="mt-1 font-mono text-xs text-sky-200 sm:text-sm">{sc.question}</p>

                    <div className="mt-3 rounded-xl border border-white/10 bg-[#080D1A] p-3 font-mono text-xs text-slate-300">
                      {sc.student_attempt_preview.map((line, i) => (
                        <div key={i} className="truncate">
                          Step {i + 1}: {line}
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap gap-2 border-t border-white/10 pt-3.5">
                    <button
                      type="button"
                      disabled={launchingId === sc.id}
                      onClick={() => handleLaunchDemo(sc.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-violet-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-violet-500 disabled:opacity-50"
                    >
                      Open Tutor
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      disabled={launchingId === sc.id}
                      onClick={() => handleLaunchDemo(sc.id, 'quick_learner')}
                      className="inline-flex items-center gap-1 rounded-lg border border-emerald-400/30 bg-emerald-500/10 px-2.5 py-1.5 text-xs font-medium text-emerald-200 hover:bg-emerald-500/20"
                    >
                      <Zap className="h-3.5 w-3.5" />
                      Quick Learner
                    </button>
                    <button
                      type="button"
                      disabled={launchingId === sc.id}
                      onClick={() => handleLaunchDemo(sc.id, 'struggling_learner')}
                      className="inline-flex items-center gap-1 rounded-lg border border-amber-400/30 bg-amber-500/10 px-2.5 py-1.5 text-xs font-medium text-amber-200 hover:bg-amber-500/20"
                    >
                      <HelpCircle className="h-3.5 w-3.5" />
                      Struggling Learner
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <CameraModal
        open={cameraTarget !== null}
        title={cameraTarget === 'question' ? 'Math Question' : 'Handwritten Attempt'}
        onClose={() => setCameraTarget(null)}
        onCapture={(file) => {
          if (cameraTarget) handleFileSelect(file, cameraTarget)
        }}
      />
    </div>
  )
}
