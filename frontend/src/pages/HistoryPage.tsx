import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Clock,
  History,
  Sparkles,
} from 'lucide-react'
import { listSessions } from '../services/api'
import type { SessionsListResponse } from '../types/thinkback'

export default function HistoryPage() {
  const [data, setData] = useState<SessionsListResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    listSessions()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load history.'))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="mx-auto max-w-7xl px-4 pb-20 pt-8 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white sm:text-3xl">
            Learning History & Conceptual Tracker
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Revisit previous problem diagnoses and track error patterns computed from your saved sessions.
          </p>
        </div>
        <Link
          to="/workspace"
          className="inline-flex items-center gap-2 rounded-xl bg-violet-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-violet-500 sm:text-sm"
        >
          <Sparkles className="h-4 w-4" />
          New Problem
        </Link>
      </div>

      {loading ? (
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="glass-card h-36 animate-pulse rounded-2xl" />
          ))}
        </div>
      ) : error ? (
        <div className="mt-6 rounded-2xl border border-rose-400/30 bg-rose-500/10 p-5 text-sm text-rose-200">
          {error}
        </div>
      ) : !data || data.total_sessions === 0 ? (
        <div className="glass-card mt-8 rounded-2xl p-10 text-center">
          <History className="mx-auto h-10 w-10 text-slate-500" />
          <h2 className="mt-3 text-lg font-semibold text-white">No Saved Sessions Yet</h2>
          <p className="mt-1 text-sm text-slate-400">
            Analyze a maths attempt or run a demo scenario to start building your conceptual history.
          </p>
          <Link
            to="/workspace?tab=demo"
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-sky-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-sky-500"
          >
            Try a Demo Scenario
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      ) : (
        <div className="mt-6 grid gap-6 lg:grid-cols-12">
          {/* Conceptual Weakness Tracker (Real SQLite Aggregates) */}
          <div className="space-y-4 lg:col-span-4">
            <div className="glass-card rounded-2xl p-5">
              <div className="flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-sky-400" />
                <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
                  Conceptual Weakness Tracker
                </h2>
              </div>
              <p className="mt-1 text-xs text-slate-400">
                Computed directly from {data.total_sessions} stored session(s) ({data.resolved_sessions} resolved).
              </p>

              <div className="mt-4 space-y-3">
                {data.weakness_tracker.length === 0 ? (
                  <p className="text-xs text-slate-400">No error categories recorded yet.</p>
                ) : (
                  data.weakness_tracker.map((stat) => {
                    const maxCount = Math.max(...data.weakness_tracker.map((w) => w.count), 1)
                    const pct = Math.round((stat.count / maxCount) * 100)
                    return (
                      <div key={stat.error_category} className="space-y-1">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-medium text-slate-200">{stat.error_category}</span>
                          <span className="font-mono text-slate-400">
                            {stat.count} ({stat.resolved_count} fixed)
                          </span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-violet-500 to-sky-400"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    )
                  })
                )}
              </div>
            </div>
          </div>

          {/* Saved Sessions List */}
          <div className="space-y-3 lg:col-span-8">
            {data.sessions.map((item) => (
              <Link
                key={item.id}
                to={`/session/${item.id}`}
                className="glass-card block rounded-2xl p-4 transition-colors hover:border-violet-400/40"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full border border-violet-400/30 bg-violet-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-violet-200">
                        {item.topic}
                      </span>
                      {item.error_category !== 'None' && (
                        <span className="rounded-md bg-rose-500/15 px-2 py-0.5 text-[11px] font-medium text-rose-200">
                          {item.error_category}
                          {item.first_incorrect_step ? ` (Step ${item.first_incorrect_step})` : ''}
                        </span>
                      )}
                      <span className="rounded-md bg-white/5 px-2 py-0.5 text-[11px] text-slate-400">
                        {item.mode.replace('_', ' ')}
                      </span>
                    </div>
                    <p className="mt-2 font-mono text-sm font-semibold text-white">
                      {item.question}
                    </p>
                  </div>

                  <div className="flex flex-col items-end gap-1.5">
                    {item.mistake_corrected ? (
                      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/35 bg-emerald-500/15 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Resolved
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/30 bg-amber-500/10 px-2.5 py-0.5 text-xs font-medium text-amber-200">
                        <Clock className="h-3.5 w-3.5" />
                        {item.understanding_status}
                      </span>
                    )}
                    <span className="text-[11px] text-slate-500">
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
