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
      accent: 'text-cyan-700 bg-cyan-500/12 border-cyan-500/25',
      to: '/library',
    },
    {
      label: 'Available Narrated Lessons',
      value: data?.available_lessons_count ?? 0,
      sub: 'Curriculum-guided & TTS',
      icon: BookOpen,
      accent: 'text-teal-700 bg-teal-500/12 border-teal-500/25',
      to: '/workspace',
    },
    {
      label: 'Simulation Sessions',
      value: data?.simulation_sessions_count ?? 0,
      sub: `${data?.recorded_simulations_count ?? 0} with saved video`,
      icon: Camera,
      accent: 'text-sky-700 bg-sky-500/12 border-sky-500/25',
      to: '/simulation',
    },
    {
      label: 'Completed Learning Sessions',
      value: data?.completed_sessions_count ?? 0,
      sub: 'Lessons & finalized simulations',
      icon: CheckCircle2,
      accent: 'text-emerald-700 bg-emerald-500/12 border-emerald-500/25',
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
      <section className="relative overflow-hidden rounded-2xl border border-slate-200 bg-gradient-to-br from-cyan-50/90 via-white to-teal-50/70 p-6 shadow-lg">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
          <div className="max-w-2xl space-y-2.5">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-medium">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/12 px-2.5 py-0.5 text-cyan-800">
                <Sparkles className="h-3 w-3" />
                SURGICAL AI • Educational Platform v0.1
              </span>
              {isJudgeDemo && (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/12 px-2.5 py-0.5 text-emerald-800">
                  <Award className="h-3 w-3" />
                  Authorized Judge Demonstration Active
                </span>
              )}
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              Welcome to Surgical AI
            </h2>
            <p className="text-sm leading-relaxed text-slate-700">
              Your intelligent environment for surgical education and simulation-based learning.
              Explore indexed laparoscopic videos, curriculum-guided AI narration, local webcam
              simulation capture, and synchronized post-session replay.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={startGuidedDemo}
              className="inline-flex items-center gap-2 rounded-xl bg-cyan-600 px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-cyan-700"
            >
              <Compass className="h-4 w-4" />
              Start Guided Demo
            </button>
            <Link
              to="/simulation"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-slate-900 transition hover:border-cyan-500/40 hover:bg-slate-100"
            >
              <Camera className="h-4 w-4 text-cyan-700" />
              Open Live Simulation
            </Link>
            <Link
              to="/library"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-slate-800 transition hover:border-slate-600 hover:text-slate-900"
            >
              <Upload className="h-4 w-4 text-slate-700" />
              Upload Video
            </Link>
          </div>
        </div>
      </section>

      {isError && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-800">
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
              className="group rounded-2xl border border-slate-200 bg-white shadow-xs p-4 transition hover:border-cyan-500/40"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <p className="text-xs font-medium text-slate-500">{m.label}</p>
                  <p className="text-2xl font-bold text-slate-900">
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
        <div className="rounded-2xl border border-slate-200 bg-white shadow-xs p-5 lg:col-span-2">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Continue Learning</h3>
              <p className="text-xs text-slate-500">
                Resume studying your latest stored surgical video or start a fresh simulation
              </p>
            </div>
            <Link
              to="/library"
              className="inline-flex items-center gap-1 text-xs font-medium text-cyan-700 hover:text-cyan-800"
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
                  <span className="rounded bg-cyan-500/12 px-2 py-0.5 text-[10px] font-semibold text-cyan-700 uppercase">
                    {latestVideo.procedure_type.replace(/_/g, ' ')}
                  </span>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-700">
                    {latestVideo.frame_count} indexed frames
                  </span>
                </div>
                <h4 className="truncate text-base font-semibold text-slate-900">
                  {latestVideo.title}
                </h4>
                <p className="line-clamp-2 text-xs text-slate-500">
                  {latestVideo.description ||
                    'Timestamped frame extraction, curriculum narration, cited Q&A, and interactive study bookmarks ready.'}
                </p>
                <div className="flex flex-wrap gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => navigate(`/lessons/${latestVideo.id}`)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-cyan-700"
                  >
                    <PlayCircle className="h-3.5 w-3.5" />
                    Open AI Learning Workspace
                  </button>
                  <Link
                    to="/assessments"
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-100"
                  >
                    Self-Assessment
                  </Link>
                </div>
              </div>
            </div>
          ) : (
            <div className="mt-4 rounded-xl border border-dashed border-slate-200 p-6 text-center text-xs text-slate-500">
              No uploaded videos found yet. Upload an MP4/MOV procedure video in the Video
              Library or capture one via Live Simulation.
            </div>
          )}
        </div>

        {/* Product Capability Transparency Card */}
        <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white shadow-xs p-5">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Cpu className="h-4 w-4 text-cyan-600" />
                Platform Capability Status
              </h3>
              <Link
                to="/capabilities"
                className="text-[11px] font-medium text-cyan-700 hover:underline"
              >
                Roadmap →
              </Link>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/60 px-3 py-2">
                <span className="text-slate-700">Video Processing (FFmpeg)</span>
                <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                  {data?.system_capabilities.ffmpeg_available ? 'Ready' : 'Checking'}
                </span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/60 px-3 py-2">
                <span className="text-slate-700">RAG Tutor &amp; Offline TTS</span>
                <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                  Implemented
                </span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/60 px-3 py-2">
                <span className="text-slate-700">2D ArUco Live Simulation</span>
                <span className="rounded bg-sky-500/15 px-2 py-0.5 text-[10px] font-semibold text-sky-700">
                  Experimental
                </span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/60 px-3 py-2">
                <span className="text-slate-700">Automated Phase &amp; Instrument AI</span>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                  {data?.system_capabilities.phase_model_ready ? 'Ready' : 'Planned / Standby'}
                </span>
              </div>
            </div>
          </div>

          <p className="mt-4 text-[11px] leading-relaxed text-slate-500">
            Curriculum explanations never fabricate automated visual detections when trained
            checkpoints are not installed.
          </p>
        </div>
      </section>

      {/* Bottom Grid: Recent Videos, Recent Simulations, Real Activity */}
      <section className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white shadow-xs p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Recent Uploaded Videos</h3>
            <Link to="/library" className="text-xs text-cyan-700 hover:underline">
              All
            </Link>
          </div>
          {data && data.recent_videos.length > 0 ? (
            <div className="space-y-2.5">
              {data.recent_videos.slice(0, 4).map((vid) => (
                <Link
                  key={vid.id}
                  to={`/lessons/${vid.id}`}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/60 p-2.5 text-xs transition hover:border-cyan-500/40"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium text-slate-900">{vid.title}</p>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      {formatFileSize(vid.file_size_bytes)} • {formatDuration(vid.duration_seconds)}
                    </p>
                  </div>
                  <span className="shrink-0 rounded bg-slate-100 px-2 py-0.5 text-[10px] text-cyan-700">
                    {vid.frame_count}f
                  </span>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">No videos uploaded yet.</p>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white shadow-xs p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Recent Simulation Sessions</h3>
            <Link to="/simulation" className="text-xs text-cyan-700 hover:underline">
              Open Studio
            </Link>
          </div>
          {data && data.recent_simulations.length > 0 ? (
            <div className="space-y-2.5">
              {data.recent_simulations.slice(0, 4).map((sim) => (
                <Link
                  key={sim.id}
                  to={sim.recorded_video_id ? `/lessons/${sim.recorded_video_id}` : '/simulation'}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/60 p-2.5 text-xs transition hover:border-cyan-500/40"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium text-slate-900">{sim.title}</p>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      {sim.frames_captured_count} frames • {formatDuration(sim.elapsed_seconds)}
                    </p>
                  </div>
                  <span className="shrink-0 rounded bg-slate-100 px-2 py-0.5 text-[10px] uppercase text-slate-700">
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
                className="inline-flex items-center gap-1 text-cyan-700 hover:underline"
              >
                <Camera className="h-3.5 w-3.5" />
                Launch webcam simulation
              </Link>
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white shadow-xs p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
              <Activity className="h-4 w-4 text-cyan-600" />
              Recent Learning Activity
            </h3>
            <Link to="/educator" className="text-xs text-cyan-700 hover:underline">
              <GraduationCap className="inline h-3.5 w-3.5" />
            </Link>
          </div>
          {data && data.recent_activity.length > 0 ? (
            <div className="space-y-2">
              {data.recent_activity.slice(0, 5).map((item) => (
                <Link
                  key={item.id}
                  to={item.route}
                  className="block rounded-xl border border-slate-200 bg-slate-50/50 px-3 py-2 text-xs transition hover:border-slate-300"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="truncate font-medium text-slate-800">{item.title}</p>
                    <span className="shrink-0 text-[10px] text-slate-500">
                      <Clock className="mr-0.5 inline h-2.5 w-2.5" />
                      {new Date(item.timestamp).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="mt-0.5 truncate text-[11px] text-slate-500">{item.subtitle}</p>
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
