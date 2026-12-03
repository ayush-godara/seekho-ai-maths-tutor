import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Brain, History, Sparkles, UploadCloud, Menu, X } from 'lucide-react'
import { fetchHealth } from '../services/api'
import type { HealthResponse } from '../types/thinkback'

export default function Navbar() {
  const location = useLocation()
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [mobileOpen, setMobileOpen] = useState(false)

  useEffect(() => {
    let active = true
    fetchHealth()
      .then((res) => {
        if (active) setHealth(res)
      })
      .catch(() => {
        if (active) setHealth(null)
      })
    return () => {
      active = false
    }
  }, [])

  const navLinks = [
    { to: '/', label: 'Overview', icon: Brain },
    { to: '/workspace', label: 'Workspace', icon: UploadCloud },
    { to: '/workspace?tab=demo', label: 'Demo Scenarios', icon: Sparkles },
    { to: '/history', label: 'Learning History', icon: History },
  ]

  const isActive = (to: string) => {
    if (to === '/workspace?tab=demo') {
      return location.pathname === '/workspace' && location.search.includes('tab=demo')
    }
    if (to === '/workspace') {
      return location.pathname === '/workspace' && !location.search.includes('tab=demo')
    }
    return location.pathname === to
  }

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-[#070B14]/85 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        <Link to="/" className="flex items-center gap-3 group">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-sky-500 shadow-lg shadow-violet-500/20 ring-1 ring-white/20 transition-transform group-hover:scale-105">
            <Brain className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-base font-bold tracking-tight text-white">ThinkBack AI</span>
              <span className="hidden rounded-full border border-violet-400/30 bg-violet-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-violet-200 sm:inline-block">
                Class 10 Maths
              </span>
            </div>
            <p className="hidden text-xs text-slate-400 sm:block">
              Diagnose reasoning, not just answers
            </p>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav className="hidden items-center gap-1.5 md:flex" aria-label="Main navigation">
          {navLinks.map((item) => {
            const Icon = item.icon
            const active = isActive(item.to)
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors ${
                  active
                    ? 'bg-violet-500/20 text-white ring-1 ring-violet-400/40'
                    : 'text-slate-300 hover:bg-white/5 hover:text-white'
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{item.label}</span>
              </Link>
            )
          })}
        </nav>

        {/* Engine Status Pill + Mobile Toggle */}
        <div className="flex items-center gap-3">
          {health ? (
            <div
              className={`hidden items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium lg:flex ${
                health.ai_configured
                  ? 'border-emerald-400/30 bg-emerald-500/10 text-emerald-300'
                  : 'border-sky-400/30 bg-sky-500/10 text-sky-300'
              }`}
              title={
                health.ai_configured
                  ? `Connected to ${health.gemini_model} + SymPy`
                  : 'Running SymPy + Deterministic Demo Engine (no Gemini key set)'
              }
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  health.ai_configured ? 'bg-emerald-400' : 'bg-sky-400'
                }`}
              />
              {health.ai_configured ? 'Live Vision + SymPy' : 'Demo & SymPy Ready'}
            </div>
          ) : (
            <div className="hidden items-center gap-2 rounded-full border border-amber-400/30 bg-amber-500/10 px-3 py-1 text-xs font-medium text-amber-300 lg:flex">
              <span className="h-2 w-2 rounded-full bg-amber-400" />
              Backend Offline
            </div>
          )}

          <button
            type="button"
            aria-label="Toggle navigation menu"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="rounded-lg border border-white/10 p-2 text-slate-300 hover:bg-white/5 md:hidden"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Nav Drawer */}
      {mobileOpen && (
        <div className="border-t border-white/10 bg-[#0B1020] px-4 py-3 md:hidden">
          <div className="flex flex-col gap-1.5">
            {navLinks.map((item) => {
              const Icon = item.icon
              const active = isActive(item.to)
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  onClick={() => setMobileOpen(false)}
                  className={`flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm font-medium ${
                    active
                      ? 'bg-violet-500/20 text-white'
                      : 'text-slate-300 hover:bg-white/5'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </Link>
              )
            })}
          </div>
        </div>
      )}
    </header>
  )
}
