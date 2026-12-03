import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  AlertCircle,
  ArrowRight,
  Brain,
  CheckCircle2,
  Compass,
  FileSearch,
  Lightbulb,
  MessageSquareWarning,
  Sparkles,
  Upload,
} from 'lucide-react'
import { useState } from 'react'
import { startDemoSession } from '../services/api'

export default function LandingPage() {
  const navigate = useNavigate()
  const [launchingDemo, setLaunchingDemo] = useState(false)

  const handleLaunchFeaturedDemo = async () => {
    setLaunchingDemo(true)
    try {
      const session = await startDemoSession('linear_distributive')
      navigate(`/session/${session.id}`)
    } catch {
      navigate('/workspace?tab=demo')
    } finally {
      setLaunchingDemo(false)
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 pb-20 pt-10 sm:px-6 lg:px-8">
      {/* Hero Section */}
      <section className="grid items-center gap-10 lg:grid-cols-12">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="lg:col-span-7"
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-violet-400/30 bg-violet-500/10 px-3.5 py-1.5 text-xs font-medium text-violet-200">
            <Sparkles className="h-3.5 w-3.5 text-violet-400" />
            Built for Class 10 Mathematics Learners
          </div>

          <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl">
            Don't just correct the answer.{' '}
            <span className="bg-gradient-to-r from-violet-400 via-sky-400 to-cyan-300 bg-clip-text text-transparent">
              Understand the mistake.
            </span>
          </h1>

          <p className="mt-5 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
            Upload a photograph of your maths question and your handwritten notebook attempt.
            ThinkBack AI pinpoints the exact line where your reasoning broke down and guides you
            like a patient teacher—never dumping the answer too early.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link
              to="/workspace"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-sky-600 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-violet-600/25 transition-all hover:from-violet-500 hover:to-sky-500"
            >
              Start Learning
              <ArrowRight className="h-4 w-4" />
            </Link>

            <button
              type="button"
              disabled={launchingDemo}
              onClick={handleLaunchFeaturedDemo}
              className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-6 py-3.5 text-sm font-semibold text-slate-100 transition-colors hover:bg-white/10 disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4 text-sky-400" />
              {launchingDemo ? 'Launching Demo...' : 'Explore Demo'}
            </button>
          </div>

          {/* 3-Step Flow */}
          <div className="mt-10 grid grid-cols-3 gap-3 border-t border-white/10 pt-6">
            {[
              { step: '01', label: 'Upload', sub: 'Question & notebook photo' },
              { step: '02', label: 'Diagnose', sub: 'Exact first broken step' },
              { step: '03', label: 'Understand', sub: 'Adaptive Socratic hints' },
            ].map((item) => (
              <div key={item.step}>
                <span className="font-mono text-xs font-semibold text-sky-400">{item.step}</span>
                <p className="mt-0.5 text-sm font-semibold text-white">{item.label}</p>
                <p className="text-xs text-slate-400">{item.sub}</p>
              </div>
            ))}
          </div>
        </motion.div>

        {/* Signature Notebook Preview Card */}
        <motion.div
          initial={{ opacity: 0, scale: 0.97 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="lg:col-span-5"
        >
          <div className="glass-card-elevated rounded-2xl border-violet-400/20 p-5 shadow-2xl shadow-violet-950/30">
            <div className="flex items-center justify-between border-b border-white/10 pb-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Sample Notebook Diagnosis
                </p>
                <p className="mt-0.5 font-mono text-sm font-semibold text-white">
                  Solve: 2(x + 3) = 14
                </p>
              </div>
              <span className="rounded-full border border-sky-400/30 bg-sky-500/10 px-2.5 py-0.5 text-[11px] font-medium text-sky-300">
                SymPy Checked
              </span>
            </div>

            <div className="mt-4 space-y-2.5 font-mono text-xs sm:text-sm">
              <div className="flex items-center justify-between rounded-lg border border-emerald-400/20 bg-emerald-500/5 px-3 py-2">
                <span className="text-slate-200">Step 1: 2(x + 3) = 14</span>
                <span className="text-[11px] font-sans font-medium text-emerald-400">Correct</span>
              </div>
              <div className="rounded-lg border border-rose-400/50 bg-rose-500/15 px-3 py-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-rose-100">Step 2: 2x + 3 = 14</span>
                  <span className="text-[11px] font-sans font-semibold text-rose-300">
                    Needs attention
                  </span>
                </div>
                <p className="mt-1.5 font-sans text-xs text-rose-200/90">
                  "You multiplied 2 by x, but what happened to the 3 inside the bracket?"
                </p>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-amber-400/20 bg-amber-500/5 px-3 py-2 opacity-80">
                <span className="text-slate-300">Step 3: 2x = 11</span>
                <span className="text-[11px] font-sans text-amber-300">Carried forward</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-amber-400/20 bg-amber-500/5 px-3 py-2 opacity-80">
                <span className="text-slate-300">Step 4: x = 5.5</span>
                <span className="text-[11px] font-sans text-amber-300">Carried forward</span>
              </div>
            </div>
          </div>
        </motion.div>
      </section>

      {/* Three Feature Cards */}
      <section className="mt-20">
        <div className="mb-8 text-center">
          <h2 className="text-2xl font-bold text-white sm:text-3xl">
            How ThinkBack AI Teaches
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Designed around how real teachers diagnose notebook work.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-3">
          {[
            {
              icon: Brain,
              title: 'Understand Your Thinking',
              desc: 'Reads your handwritten solution line-by-line instead of ignoring your work. Ambiguous handwriting is flagged for confirmation rather than guessed.',
              accent: 'from-violet-500/20 to-violet-500/5 text-violet-300',
            },
            {
              icon: FileSearch,
              title: 'Find the Exact Mistake',
              desc: 'Separates the first broken step from downstream carried-forward arithmetic, backed by SymPy symbolic equation checking where applicable.',
              accent: 'from-rose-500/20 to-rose-500/5 text-rose-300',
            },
            {
              icon: Lightbulb,
              title: 'Learn Through Guided Hints',
              desc: 'Uses a 5-level adaptive state machine. Quick learners confirm in one nudge; struggling learners automatically receive simpler examples.',
              accent: 'from-sky-500/20 to-sky-500/5 text-sky-300',
            },
          ].map((card) => {
            const Icon = card.icon
            return (
              <div key={card.title} className="glass-card rounded-2xl p-6 transition-transform hover:-translate-y-0.5">
                <div
                  className={`inline-flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br ${card.accent} ring-1 ring-white/10`}
                >
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-lg font-semibold text-white">{card.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{card.desc}</p>
              </div>
            )
          })}
        </div>
      </section>

      {/* Conventional AI Chatbots vs ThinkBack AI */}
      <section className="mt-20">
        <div className="glass-card rounded-3xl p-6 sm:p-8">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold text-white sm:text-2xl">
                Why Conventional Maths Chatbots Fall Short
              </h2>
              <p className="mt-1 text-sm text-slate-400">
                Getting the final answer from a chatbot hides where the conceptual gap actually lives.
              </p>
            </div>
            <Link
              to="/workspace?tab=demo"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-sky-400 hover:text-sky-300"
            >
              Try 8 Class 10 Scenarios
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            <div className="rounded-2xl border border-rose-400/20 bg-rose-950/20 p-5">
              <div className="flex items-center gap-2 text-sm font-semibold text-rose-300">
                <MessageSquareWarning className="h-4 w-4" />
                Conventional AI Chatbot
              </div>
              <ul className="mt-4 space-y-2.5 text-sm text-slate-300">
                <li className="flex items-start gap-2">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                  Ignores the student's notebook attempt and prints a fresh full solution.
                </li>
                <li className="flex items-start gap-2">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                  Marks the entire problem "wrong" instead of isolating Step 2 vs carried errors.
                </li>
                <li className="flex items-start gap-2">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                  Gives the same wall of text whether the student needs a nudge or a simpler example.
                </li>
              </ul>
            </div>

            <div className="rounded-2xl border border-emerald-400/25 bg-emerald-950/20 p-5">
              <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
                <Compass className="h-4 w-4" />
                ThinkBack AI Tutor
              </div>
              <ul className="mt-4 space-y-2.5 text-sm text-slate-200">
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                  Reads every line of the student's work and preserves their reasoning.
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                  Pinpoints the first broken mathematical step with SymPy symbolic checks.
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                  Adapts hints live to Quick Learners vs Struggling Learners, then verifies re-attempts.
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
