import { useQuery } from '@tanstack/react-query'
import {
  Activity,
  AlertTriangle,
  Camera,
  Clock,
  Film,
  KeyRound,
  ShieldCheck,
  Stethoscope,
} from 'lucide-react'
import type { ReactNode } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { fetchHealth, formatTrialHoursMinutes } from '../lib/api'
import { useLicensing } from '../licensing/LicensingContext'

export function Layout({ children }: { children: ReactNode }) {
  const location = useLocation()
  const { data: health, isError } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 30000,
  })
  const { entitlement, beginOrResumeTrial, networkUnavailable } = useLicensing()

  const showAccessNoticeBar =
    location.pathname !== '/license' &&
    entitlement &&
    (entitlement.state === 'NOT_STARTED' ||
      entitlement.state === 'PAUSED' ||
      entitlement.state === 'EXPIRED')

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
          <div className="flex flex-wrap items-center gap-5">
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
              <NavLink
                to="/license"
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 transition ${
                    isActive
                      ? 'bg-cyan-500/15 text-cyan-300'
                      : 'text-slate-400 hover:text-white'
                  }`
                }
              >
                <KeyRound className="h-3.5 w-3.5" />
                Access &amp; License
              </NavLink>
            </nav>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            {entitlement && (
              <Link
                to="/license"
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium transition ${
                  entitlement.state === 'ACTIVATED'
                    ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                    : entitlement.state === 'EXPIRED'
                      ? 'border-rose-500/40 bg-rose-500/15 text-rose-300'
                      : entitlement.state === 'ACTIVE'
                        ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-200'
                        : 'border-amber-500/40 bg-amber-500/10 text-amber-200'
                }`}
              >
                {entitlement.state === 'ACTIVATED' ? (
                  <>
                    <ShieldCheck className="h-3.5 w-3.5" />
                    Licensed • {entitlement.license_plan ?? 'Activated'}
                  </>
                ) : entitlement.state === 'EXPIRED' ? (
                  <>
                    <KeyRound className="h-3.5 w-3.5" />
                    Trial Expired • Activate Key
                  </>
                ) : (
                  <>
                    <Clock className="h-3.5 w-3.5" />
                    {entitlement.state === 'ACTIVE'
                      ? `Trial: ${formatTrialHoursMinutes(entitlement.trial_remaining_seconds)} left`
                      : `${entitlement.state.replace('_', ' ')} • ${formatTrialHoursMinutes(entitlement.trial_remaining_seconds)}`}
                  </>
                )}
              </Link>
            )}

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

      {networkUnavailable && (
        <div className="border-b border-rose-500/30 bg-rose-500/10 px-4 py-2 text-center text-xs text-rose-200">
          Licensing server connection interrupted — restricted operations will pause after
          offline grace until reconnected.
        </div>
      )}

      {showAccessNoticeBar && entitlement && (
        <div className="border-b border-cyan-500/20 bg-slate-900/90 px-4 py-2 text-xs">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
            <p className="text-slate-200">
              {entitlement.state === 'EXPIRED'
                ? 'Your 10-hour trial allowance reached 0m. Saved lessons and study notes remain viewable; enter a license key to resume uploads, AI tutoring, and live simulation.'
                : entitlement.state === 'PAUSED'
                  ? `Your 10-hour trial is paused (${formatTrialHoursMinutes(entitlement.trial_remaining_seconds)} remaining). Resume trial or activate a license key to run AI or simulation workflows.`
                  : 'Welcome to Surgical AI v0.1. Start your free 10-hour cumulative trial or activate a license key to upload videos, run AI instruction, and launch live simulation.'}
            </p>
            <div className="flex items-center gap-2">
              {entitlement.state !== 'EXPIRED' && (
                <button
                  type="button"
                  onClick={() => void beginOrResumeTrial()}
                  className="rounded-lg bg-emerald-500 px-3 py-1 font-semibold text-slate-950 hover:bg-emerald-400"
                >
                  {entitlement.state === 'NOT_STARTED'
                    ? 'Start 10-Hour Trial'
                    : 'Continue Trial'}
                </button>
              )}
              <Link
                to="/license"
                className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1 font-semibold text-cyan-200 hover:bg-cyan-500/20"
              >
                Activate License Key
              </Link>
            </div>
          </div>
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
    </div>
  )
}
