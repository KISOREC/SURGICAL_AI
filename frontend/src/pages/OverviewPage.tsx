import { useQuery } from '@tanstack/react-query'
import {
  Activity,
  ArrowRight,
  Award,
  BookOpen,
  Camera,
  CheckCircle2,
  Clock,
  Compass,
  Cpu,
  Film,
  GraduationCap,
  PlayCircle,
  Sparkles,
  Upload,
} from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import {
  fetchDashboardSummary,
  formatDuration,
  formatFileSize,
  resolveMediaUrl,
} from '../lib/api'
import { useLicensing } from '../licensing/LicensingContext'
import { useDemoStore } from '../stores/useDemoStore'

export function OverviewPage() {
  const navigate = useNavigate()
  const { openDrawer, setStep } = useDemoStore()
  const { entitlement } = useLicensing()

  const { data, isLoading, isError } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: fetchDashboardSummary,
    refetchInterval: 30000,
  })

  const latestVideo = data?.recent_videos[0] ?? null
  const isJudgeDemo = entitlement?.state === 'JUDGE_DEMO' || entitlement?.judge_demo_active

  const metrics = [
    {
      label: 'Uploaded Educational Videos',
      value: data?.uploaded_videos_count ?? 0,
      sub: `${data?.processed_videos_count ?? 0} frame-indexed`,
      icon: Film,
      accent: 'text-cyan-300 bg-cyan-500/12 border-cyan-500/25',
      to: '/library',
    },
    {
      label: 'Available Narrated Lessons',
      value: data?.available_lessons_count ?? 0,
      sub: 'Curriculum-guided & TTS',
      icon: BookOpen,
      accent: 'text-teal-300 bg-teal-500/12 border-teal-500/25',
      to: '/workspace',
    },
    {
      label: 'Simulation Sessions',
      value: data?.simulation_sessions_count ?? 0,
      sub: `${data?.recorded_simulations_count ?? 0} with saved video`,
      icon: Camera,
      accent: 'text-sky-300 bg-sky-500/12 border-sky-500/25',
      to: '/simulation',
    },
    {
      label: 'Completed Learning Sessions',
      value: data?.completed_sessions_count ?? 0,
      sub: 'Lessons & finalized simulations',
      icon: CheckCircle2,
      accent: 'text-emerald-300 bg-emerald-500/12 border-emerald-500/25',
      to: '/replay',
    },
  ]

  const startGuidedDemo = () => {
    setStep(0)
    openDrawer()
  }

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <section className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-gradient-to-br from-[#0d192b] via-[#0b1322] to-[#08101c] p-6 shadow-lg">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
          <div className="max-w-2xl space-y-2.5">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-medium">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/12 px-2.5 py-0.5 text-cyan-200">
                <Sparkles className="h-3 w-3" />
                SURGICAL AI • Educational Platform v0.1
              </span>
              {isJudgeDemo && (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/12 px-2.5 py-0.5 text-emerald-200">
                  <Award className="h-3 w-3" />
                  Authorized Judge Demonstration Active
                </span>
              )}
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Welcome to Surgical AI
            </h2>
            <p className="text-sm leading-relaxed text-slate-300">
              Your intelligent environment for surgical education and simulation-based learning.
              Explore indexed laparoscopic videos, curriculum-guided AI narration, local webcam
              simulation capture, and synchronized post-session replay.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={startGuidedDemo}
              className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2.5 text-xs font-semibold text-slate-950 shadow-sm transition hover:bg-cyan-400"
            >
              <Compass className="h-4 w-4" />
              Start Guided Demo
            </button>
            <Link
              to="/simulation"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/90 px-4 py-2.5 text-xs font-semibold text-white transition hover:border-cyan-500/40 hover:bg-slate-800"
            >
              <Camera className="h-4 w-4 text-cyan-300" />
              Open Live Simulation
            </Link>
            <Link
              to="/library"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/90 px-4 py-2.5 text-xs font-semibold text-slate-200 transition hover:border-slate-600 hover:text-white"
            >
              <Upload className="h-4 w-4 text-slate-300" />
              Upload Video
            </Link>
          </div>
        </div>
      </section>

      {isError && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
          Unable to load live dashboard metrics from the local backend on port 8000.
        </div>
      )}

      {/* Database-backed Metric Cards */}
      <section aria-label="Workspace Metrics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map((m) => {
          const Icon = m.icon
          return (
            <Link
              key={m.label}
              to={m.to}
              className="group rounded-2xl border border-slate-800/80 bg-[#0b1322] p-4 transition hover:border-cyan-500/40"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <p className="text-xs font-medium text-slate-400">{m.label}</p>
                  <p className="text-2xl font-bold text-white">
                    {isLoading ? '—' : m.value}
                  </p>
                  <p className="text-[11px] text-slate-500">{m.sub}</p>
                </div>
                <div className={`rounded-xl border p-2.5 ${m.accent}`}>
                  <Icon className="h-4.5 w-4.5" />
                </div>
              </div>
            </Link>
          )
        })}
      </section>

      {/* Continue Learning + Capability Summary */}
      <section className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-800/80 bg-[#0b1322] p-5 lg:col-span-2">
          <div className="flex items-center justify-between border-b border-slate-800/80 pb-3">
            <div>
              <h3 className="text-sm font-semibold text-white">Continue Learning</h3>
              <p className="text-xs text-slate-400">
                Resume studying your latest stored surgical video or start a fresh simulation
              </p>
            </div>
            <Link
              to="/library"
              className="inline-flex items-center gap-1 text-xs font-medium text-cyan-300 hover:text-cyan-200"
            >
              View Library
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {latestVideo ? (
            <div className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-center">
              <div className="relative aspect-video w-full shrink-0 overflow-hidden rounded-xl border border-slate-800 bg-slate-950 sm:w-56">
                {latestVideo.thumbnail_url ? (
                  <img
                    src={resolveMediaUrl(latestVideo.thumbnail_url)}
                    alt={latestVideo.title}
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <div className="flex h-full w-full items-center justify-center text-slate-600">
                    <Film className="h-8 w-8" />
                  </div>
                )}
                <span className="absolute right-2 bottom-2 rounded bg-black/80 px-1.5 py-0.5 font-mono text-[10px] text-white">
                  {formatDuration(latestVideo.duration_seconds)}
                </span>
              </div>

              <div className="min-w-0 flex-1 space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-cyan-500/12 px-2 py-0.5 text-[10px] font-semibold text-cyan-300 uppercase">
                    {latestVideo.procedure_type.replace(/_/g, ' ')}
                  </span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-300">
                    {latestVideo.frame_count} indexed frames
                  </span>
                </div>
                <h4 className="truncate text-base font-semibold text-white">
                  {latestVideo.title}
                </h4>
                <p className="line-clamp-2 text-xs text-slate-400">
                  {latestVideo.description ||
                    'Timestamped frame extraction, curriculum narration, cited Q&A, and interactive study bookmarks ready.'}
                </p>
                <div className="flex flex-wrap gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => navigate(`/lessons/${latestVideo.id}`)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
                  >
                    <PlayCircle className="h-3.5 w-3.5" />
                    Open AI Learning Workspace
                  </button>
                  <Link
                    to="/assessments"
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
                  >
                    Self-Assessment
                  </Link>
                </div>
              </div>
            </div>
          ) : (
            <div className="mt-4 rounded-xl border border-dashed border-slate-800 p-6 text-center text-xs text-slate-400">
              No uploaded videos found yet. Upload an MP4/MOV procedure video in the Video
              Library or capture one via Live Simulation.
            </div>
          )}
        </div>

        {/* Product Capability Transparency Card */}
        <div className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#0b1322] p-5">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
                <Cpu className="h-4 w-4 text-cyan-400" />
                Platform Capability Status
              </h3>
              <Link
                to="/capabilities"
                className="text-[11px] font-medium text-cyan-300 hover:underline"
              >
                Roadmap →
              </Link>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2">
                <span className="text-slate-300">Video Processing (FFmpeg)</span>
                <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
                  {data?.system_capabilities.ffmpeg_available ? 'Ready' : 'Checking'}
                </span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2">
                <span className="text-slate-300">RAG Tutor &amp; Offline TTS</span>
                <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
                  Implemented
                </span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2">
                <span className="text-slate-300">2D ArUco Live Simulation</span>
                <span className="rounded bg-sky-500/15 px-2 py-0.5 text-[10px] font-semibold text-sky-300">
                  Experimental
                </span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2">
                <span className="text-slate-300">Automated Phase &amp; Instrument AI</span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-slate-300">
                  {data?.system_capabilities.phase_model_ready ? 'Ready' : 'Planned / Standby'}
                </span>
              </div>
            </div>
          </div>

          <p className="mt-4 text-[11px] leading-relaxed text-slate-400">
            Curriculum explanations never fabricate automated visual detections when trained
            checkpoints are not installed.
          </p>
        </div>
      </section>

      {/* Bottom Grid: Recent Videos, Recent Simulations, Real Activity */}
      <section className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-800/80 bg-[#0b1322] p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Recent Uploaded Videos</h3>
            <Link to="/library" className="text-xs text-cyan-300 hover:underline">
              All
            </Link>
          </div>
          {data && data.recent_videos.length > 0 ? (
            <div className="space-y-2.5">
              {data.recent_videos.slice(0, 4).map((vid) => (
                <Link
                  key={vid.id}
                  to={`/lessons/${vid.id}`}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-800/80 bg-slate-950/60 p-2.5 text-xs transition hover:border-cyan-500/40"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium text-slate-100">{vid.title}</p>
                    <p className="mt-0.5 text-[11px] text-slate-400">
                      {formatFileSize(vid.file_size_bytes)} • {formatDuration(vid.duration_seconds)}
                    </p>
                  </div>
                  <span className="shrink-0 rounded bg-slate-800 px-2 py-0.5 text-[10px] text-cyan-300">
                    {vid.frame_count}f
                  </span>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">No videos uploaded yet.</p>
          )}
        </div>

        <div className="rounded-2xl border border-slate-800/80 bg-[#0b1322] p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Recent Simulation Sessions</h3>
            <Link to="/simulation" className="text-xs text-cyan-300 hover:underline">
              Open Studio
            </Link>
          </div>
          {data && data.recent_simulations.length > 0 ? (
            <div className="space-y-2.5">
              {data.recent_simulations.slice(0, 4).map((sim) => (
                <Link
                  key={sim.id}
                  to={sim.recorded_video_id ? `/lessons/${sim.recorded_video_id}` : '/simulation'}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-800/80 bg-slate-950/60 p-2.5 text-xs transition hover:border-cyan-500/40"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium text-slate-100">{sim.title}</p>
                    <p className="mt-0.5 text-[11px] text-slate-400">
                      {sim.frames_captured_count} frames • {formatDuration(sim.elapsed_seconds)}
                    </p>
                  </div>
                  <span className="shrink-0 rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-slate-300">
                    {sim.status}
                  </span>
                </Link>
              ))}
            </div>
          ) : (
            <div className="space-y-2 text-xs text-slate-500">
              <p>No simulation sessions recorded yet.</p>
              <Link
                to="/simulation"
                className="inline-flex items-center gap-1 text-cyan-300 hover:underline"
              >
                <Camera className="h-3.5 w-3.5" />
                Launch webcam simulation
              </Link>
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-800/80 bg-[#0b1322] p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="flex items-center gap-1.5 text-sm font-semibold text-white">
              <Activity className="h-4 w-4 text-cyan-400" />
              Recent Learning Activity
            </h3>
            <Link to="/educator" className="text-xs text-cyan-300 hover:underline">
              <GraduationCap className="inline h-3.5 w-3.5" />
            </Link>
          </div>
          {data && data.recent_activity.length > 0 ? (
            <div className="space-y-2">
              {data.recent_activity.slice(0, 5).map((item) => (
                <Link
                  key={item.id}
                  to={item.route}
                  className="block rounded-xl border border-slate-800/70 bg-slate-950/50 px-3 py-2 text-xs transition hover:border-slate-700"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="truncate font-medium text-slate-200">{item.title}</p>
                    <span className="shrink-0 text-[10px] text-slate-500">
                      <Clock className="mr-0.5 inline h-2.5 w-2.5" />
                      {new Date(item.timestamp).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="mt-0.5 truncate text-[11px] text-slate-400">{item.subtitle}</p>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">
              Activity appears automatically as you upload videos, create study notes, and run
              simulations.
            </p>
          )}
        </div>
      </section>
    </div>
  )
}
