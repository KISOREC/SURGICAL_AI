import { type FormEvent, type ReactNode, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  Activity,
  Award,
  BookOpen,
  Camera,
  ClipboardCheck,
  Clock,
  Compass,
  Film,
  GraduationCap,
  KeyRound,
  LayoutDashboard,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  PlaySquare,
  Search,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Stethoscope,
  Video,
  X,
} from 'lucide-react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { fetchHealth, formatTrialHoursMinutes } from '../lib/api'
import { useLicensing } from '../licensing/LicensingContext'
import { useDemoStore } from '../stores/useDemoStore'
import { GuidedDemoDrawer } from './GuidedDemoDrawer'

interface NavItem {
  label: string
  to: string
  icon: typeof LayoutDashboard
  end?: boolean
}

const SIDEBAR_ITEMS: NavItem[] = [
  { label: 'Overview', to: '/', icon: LayoutDashboard, end: true },
  { label: 'Video Library', to: '/library', icon: Film },
  { label: 'AI Learning Workspace', to: '/workspace', icon: PlaySquare },
  { label: 'Live Simulation', to: '/simulation', icon: Camera },
  { label: 'Session Replay', to: '/replay', icon: Video },
  { label: 'Assessments', to: '/assessments', icon: ClipboardCheck },
  { label: 'Educator Workspace', to: '/educator', icon: GraduationCap },
  { label: 'Documentation', to: '/capabilities', icon: BookOpen },
  { label: 'Settings', to: '/settings', icon: Settings },
]

function resolvePageMeta(pathname: string): { title: string; breadcrumb: string } {
  if (pathname === '/') return { title: 'Overview', breadcrumb: 'Dashboard' }
  if (pathname.startsWith('/library')) return { title: 'Video Library', breadcrumb: 'Media & Ingestion' }
  if (pathname.startsWith('/lessons/') || pathname.startsWith('/workspace')) {
    return { title: 'AI Learning Workspace', breadcrumb: 'Video & Instructor' }
  }
  if (pathname.startsWith('/simulation')) {
    return { title: 'Live Simulation Studio', breadcrumb: 'Webcam & Sync Narration' }
  }
  if (pathname.startsWith('/replay')) {
    return { title: 'Session Replay', breadcrumb: 'Post-Session Learning Mode' }
  }
  if (pathname.startsWith('/assessments')) {
    return { title: 'Assessments', breadcrumb: 'Self-Check Knowledge Review' }
  }
  if (pathname.startsWith('/educator')) {
    return { title: 'Educator Workspace', breadcrumb: 'Annotations & Future Review' }
  }
  if (pathname.startsWith('/capabilities')) {
    return { title: 'Product Capabilities & Roadmap', breadcrumb: 'Documentation' }
  }
  if (pathname.startsWith('/settings') || pathname.startsWith('/license')) {
    return { title: 'Settings & Access Control', breadcrumb: 'Access & Environment' }
  }
  return { title: 'Surgical AI', breadcrumb: 'Workspace' }
}

export function Layout({ children }: { children: ReactNode }) {
  const location = useLocation()
  const navigate = useNavigate()
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const { openDrawer } = useDemoStore()

  const { data: health, isError } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 30000,
  })

  const { entitlement, beginOrResumeTrial, networkUnavailable } = useLicensing()
  const pageMeta = resolvePageMeta(location.pathname)

  const isJudgeDemo = entitlement?.state === 'JUDGE_DEMO' || entitlement?.judge_demo_active
  const showAccessNoticeBar =
    !isJudgeDemo &&
    location.pathname !== '/license' &&
    location.pathname !== '/settings' &&
    entitlement &&
    (entitlement.state === 'NOT_STARTED' ||
      entitlement.state === 'PAUSED' ||
      entitlement.state === 'EXPIRED')

  const handleSearch = (e: FormEvent) => {
    e.preventDefault()
    const q = searchQuery.trim()
    navigate(q ? `/library?q=${encodeURIComponent(q)}` : '/library')
    setMobileMenuOpen(false)
  }

  const renderSidebarContent = (compact: boolean) => (
    <div className="flex h-full flex-col justify-between">
      <div className="space-y-4">
        <div className="flex items-center justify-between px-2 pt-1">
          <Link
            to="/"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2.5 overflow-hidden"
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-cyan-500/30 bg-gradient-to-br from-cyan-500/20 to-teal-500/10 text-cyan-300">
              <Stethoscope className="h-4.5 w-4.5" />
            </div>
            {!compact && (
              <div className="min-w-0">
                <p className="truncate text-sm font-bold tracking-tight text-white">
                  SURGICAL AI
                </p>
                <p className="truncate text-[10px] font-medium text-slate-400">
                  Surgical Education Platform
                </p>
              </div>
            )}
          </Link>

          <button
            type="button"
            onClick={() => setSidebarCollapsed((c) => !c)}
            aria-label={compact ? 'Expand sidebar' : 'Collapse sidebar'}
            className="hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-800/80 hover:text-white lg:inline-flex"
          >
            {compact ? (
              <PanelLeftOpen className="h-4 w-4" />
            ) : (
              <PanelLeftClose className="h-4 w-4" />
            )}
          </button>
        </div>

        <nav aria-label="Primary Navigation" className="space-y-1">
          {SIDEBAR_ITEMS.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileMenuOpen(false)}
                title={compact ? item.label : undefined}
                className={({ isActive }) => {
                  const lessonWorkspaceActive =
                    item.to === '/workspace' && location.pathname.startsWith('/lessons/')
                  const active = isActive || lessonWorkspaceActive
                  return `flex items-center gap-3 rounded-xl px-3 py-2 text-xs font-medium transition ${
                    active
                      ? 'border border-cyan-500/30 bg-cyan-500/12 text-cyan-200 shadow-sm'
                      : 'border border-transparent text-slate-400 hover:bg-slate-900 hover:text-slate-100'
                  }`
                }}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!compact && <span className="truncate">{item.label}</span>}
              </NavLink>
            )
          })}
        </nav>
      </div>

      {!compact && (
        <div className="space-y-2 border-t border-slate-800/80 pt-3">
          {isJudgeDemo ? (
            <Link
              to="/settings"
              className="block rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3 text-xs transition hover:border-cyan-400/50"
            >
              <div className="flex items-center gap-1.5 font-semibold text-cyan-200">
                <Award className="h-3.5 w-3.5 text-cyan-300" />
                Judge Demo Edition
              </div>
              <p className="mt-1 text-[11px] text-slate-300">
                {entitlement?.judge_demo_event_name ?? 'Authorized Demonstration Profile'}
              </p>
            </Link>
          ) : (
            <Link
              to="/settings"
              className="block rounded-xl border border-slate-800 bg-slate-900/80 p-3 text-xs transition hover:border-slate-700"
            >
              <p className="font-medium text-slate-200">
                {entitlement?.state === 'ACTIVATED'
                  ? 'Licensed Workstation'
                  : entitlement
                    ? `Trial: ${formatTrialHoursMinutes(entitlement.trial_remaining_seconds)}`
                    : 'Access & License'}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Manage trial, license key &amp; system status
              </p>
            </Link>
          )}
        </div>
      )}
    </div>
  )

  return (
    <div className="flex min-h-screen bg-[#060b14] text-slate-100">
      {/* Desktop Collapsible Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-slate-800/80 bg-[#080f1c] p-3 transition-all duration-200 lg:block ${
          sidebarCollapsed ? 'w-[72px]' : 'w-64'
        }`}
      >
        {renderSidebarContent(sidebarCollapsed)}
      </aside>

      {/* Mobile / Tablet Slide-over Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={() => setMobileMenuOpen(false)}
          />
          <aside className="relative z-10 flex w-64 flex-col border-r border-slate-800 bg-[#080f1c] p-3">
            <div className="mb-2 flex justify-end">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation menu"
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            {renderSidebarContent(false)}
          </aside>
        </div>
      )}

      {/* Main Content Shell */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Bar */}
        <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#080f1c]/90 backdrop-blur-md">
          <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(true)}
                aria-label="Open navigation menu"
                className="rounded-lg border border-slate-800 p-1.5 text-slate-300 hover:bg-slate-800 lg:hidden"
              >
                <Menu className="h-4 w-4" />
              </button>
              <div>
                <p className="text-[10px] font-medium tracking-wide text-slate-400 uppercase">
                  Surgical AI • {pageMeta.breadcrumb}
                </p>
                <h1 className="text-sm font-semibold text-white sm:text-base">
                  {pageMeta.title}
                </h1>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              <form onSubmit={handleSearch} className="hidden md:block">
                <div className="relative">
                  <Search className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
                  <input
                    type="search"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search videos & sessions..."
                    aria-label="Search videos and sessions"
                    className="w-48 rounded-lg border border-slate-800 bg-slate-950/90 py-1.5 pr-3 pl-8 text-xs text-slate-200 placeholder:text-slate-500 focus:border-cyan-500/60 focus:outline-none lg:w-56"
                  />
                </div>
              </form>

              <button
                type="button"
                onClick={openDrawer}
                className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/35 bg-cyan-500/12 px-2.5 py-1.5 font-medium text-cyan-200 transition hover:bg-cyan-500/20"
              >
                <Compass className="h-3.5 w-3.5" />
                Guided Demo
              </button>

              {entitlement && (
                <Link
                  to="/settings"
                  className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium transition ${
                    isJudgeDemo
                      ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-200'
                      : entitlement.state === 'ACTIVATED'
                        ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                        : entitlement.state === 'EXPIRED'
                          ? 'border-rose-500/40 bg-rose-500/15 text-rose-300'
                          : entitlement.state === 'ACTIVE'
                            ? 'border-teal-500/40 bg-teal-500/15 text-teal-200'
                            : 'border-amber-500/40 bg-amber-500/10 text-amber-200'
                  }`}
                >
                  {isJudgeDemo ? (
                    <>
                      <Award className="h-3.5 w-3.5" />
                      Judge Demo Edition
                    </>
                  ) : entitlement.state === 'ACTIVATED' ? (
                    <>
                      <ShieldCheck className="h-3.5 w-3.5" />
                      Licensed • {entitlement.license_plan ?? 'Pro'}
                    </>
                  ) : entitlement.state === 'EXPIRED' ? (
                    <>
                      <KeyRound className="h-3.5 w-3.5" />
                      Trial Expired
                    </>
                  ) : (
                    <>
                      <Clock className="h-3.5 w-3.5" />
                      {entitlement.state === 'ACTIVE'
                        ? `Trial: ${formatTrialHoursMinutes(entitlement.trial_remaining_seconds)}`
                        : `${entitlement.state.replace('_', ' ')}`}
                    </>
                  )}
                </Link>
              )}

              <Link
                to="/capabilities"
                title="System & capability status"
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 ${
                  isError
                    ? 'border-rose-500/40 bg-rose-500/10 text-rose-300'
                    : health?.status === 'ok'
                      ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                      : 'border-slate-700 bg-slate-900 text-slate-300'
                }`}
              >
                <Activity className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">
                  {isError ? 'Offline' : health?.status === 'ok' ? 'System Ready' : 'Connecting'}
                </span>
              </Link>

              <Link
                to="/settings"
                aria-label="Open Settings"
                className="rounded-lg border border-slate-800 p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <Settings className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </header>

        {networkUnavailable && (
          <div className="border-b border-rose-500/30 bg-rose-500/10 px-4 py-2 text-center text-xs text-rose-200">
            Backend connection interrupted — check local FastAPI server status on port 8000.
          </div>
        )}

        {showAccessNoticeBar && entitlement && (
          <div className="border-b border-cyan-500/20 bg-slate-900/90 px-4 py-2 text-xs">
            <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
              <p className="text-slate-200">
                {entitlement.state === 'EXPIRED'
                  ? 'Your 10-hour trial allowance has ended. Saved lessons and study notes remain viewable; enter a license key to unlock new processing.'
                  : entitlement.state === 'PAUSED'
                    ? `10-hour trial paused (${formatTrialHoursMinutes(entitlement.trial_remaining_seconds)} remaining). Resume trial or activate a key.`
                    : 'Welcome to Surgical AI. Start your 10-hour evaluation trial or activate a license key to unlock uploads and live simulation.'}
              </p>
              <div className="flex items-center gap-2">
                {entitlement.state !== 'EXPIRED' && (
                  <button
                    type="button"
                    onClick={() => void beginOrResumeTrial()}
                    className="rounded-lg bg-emerald-500 px-3 py-1 font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    {entitlement.state === 'NOT_STARTED' ? 'Start 10-Hour Trial' : 'Resume Trial'}
                  </button>
                )}
                <Link
                  to="/settings"
                  className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1 font-semibold text-cyan-200 hover:bg-cyan-500/20"
                >
                  Open Access Screen
                </Link>
              </div>
            </div>
          </div>
        )}

        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6">
          {children}
        </main>

        <footer className="border-t border-slate-800/70 bg-[#080f1c]/70 px-4 py-2.5 text-center text-[11px] text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-cyan-400/80" />
            Educational &amp; simulation-training platform only. Never use for live clinical
            navigation or in place of qualified surgical supervision.
          </span>
        </footer>
      </div>

      <GuidedDemoDrawer />
    </div>
  )
}
