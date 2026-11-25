import { useQuery } from '@tanstack/react-query'
import { Activity, AlertTriangle, Camera, Film, Stethoscope } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { fetchHealth } from '../lib/api'

export function Layout({ children }: { children: ReactNode }) {
  const { data: health, isError } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 30000,
  })

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <div className="border-b border-amber-500/20 bg-amber-500/10 px-4 py-1.5 text-center text-xs text-amber-200">
        <span className="inline-flex items-center gap-1.5">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
          Educational &amp; simulation-training platform only. Never use for live clinical
          navigation or in place of qualified surgical supervision.
        </span>
      </div>

      <header className="border-b border-slate-800 bg-slate-900/70 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-5">
            <Link to="/" className="flex items-center gap-2.5">
              <div className="rounded-lg bg-cyan-500/15 p-2 text-cyan-400">
                <Stethoscope className="h-5 w-5" />
              </div>
              <div>
                <span className="text-base font-bold tracking-tight text-white">
                  Surgical AI
                </span>
                <span className="ml-2 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-medium text-cyan-300">
                  v0.1
                </span>
              </div>
            </Link>

            <nav className="flex items-center gap-1.5 text-xs font-medium">
              <NavLink
                to="/"
                end
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 transition ${
                    isActive
                      ? 'bg-cyan-500/15 text-cyan-300'
                      : 'text-slate-400 hover:text-white'
                  }`
                }
              >
                <Film className="h-3.5 w-3.5" />
                Lesson Library
              </NavLink>
              <NavLink
                to="/simulation"
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 transition ${
                    isActive
                      ? 'bg-cyan-500/15 text-cyan-300'
                      : 'text-slate-400 hover:text-white'
                  }`
                }
              >
                <Camera className="h-3.5 w-3.5" />
                Live Simulation
              </NavLink>
            </nav>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 ${
                isError
                  ? 'border-rose-500/40 bg-rose-500/10 text-rose-300'
                  : health?.status === 'ok'
                    ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                    : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              {isError
                ? 'Backend Offline'
                : health
                  ? `API ${health.status.toUpperCase()} • DB ${health.database_status}`
                  : 'Checking API...'}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
    </div>
  )
}
