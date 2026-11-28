import { useQuery } from '@tanstack/react-query'
import {
  Camera,
  Clock,
  Download,
  FileText,
  Film,
  Lock,
  PlayCircle,
  Video,
} from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import {
  fetchSimulationSessions,
  formatDuration,
  resolveMediaUrl,
} from '../lib/api'
import { useLicensing } from '../licensing/LicensingContext'

export function SessionReplayPage() {
  const navigate = useNavigate()
  const { hasFeature } = useLicensing()

  const { data: sessions = [], isLoading, isError } = useQuery({
    queryKey: ['sim-sessions'],
    queryFn: fetchSimulationSessions,
  })

  const recordedSessions = sessions.filter((s) => Boolean(s.recorded_video_id))
  const unrecordedSessions = sessions.filter((s) => !s.recorded_video_id)

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Post-Session Synchronized Replay</h2>
          <p className="mt-1 text-xs text-slate-500">
            Reopen saved simulation sessions to review untouched camera video with lockstep live
            instructor WAV audio, captions, bookmarks, and optional combined MP4 export.
          </p>
        </div>

        <Link
          to="/simulation"
          className="inline-flex items-center gap-2 rounded-xl bg-cyan-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-cyan-700"
        >
          <Camera className="h-3.5 w-3.5" />
          Record New Simulation
        </Link>
      </section>

      {isLoading && (
        <div className="rounded-2xl border border-slate-200 bg-white shadow-xs p-8 text-center text-sm text-slate-500">
          Loading saved simulation sessions...
        </div>
      )}

      {isError && (
        <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-sm text-rose-800">
          Unable to load simulation sessions from the backend API.
        </div>
      )}

      {!isLoading && recordedSessions.length === 0 && (
        <div className="rounded-2xl border border-dashed border-slate-200 bg-white/95 shadow-xs p-10 text-center">
          <Video className="mx-auto h-9 w-9 text-slate-500" />
          <p className="mt-3 text-sm font-medium text-slate-800">
            No recorded simulation videos available yet
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Open Live Simulation, enable local recording consent, record a session with live
            instructor narration, and stop recording to unlock synchronized post-session replay.
          </p>
          <Link
            to="/simulation"
            className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-700"
          >
            Go to Live Simulation Studio
          </Link>
        </div>
      )}

      {recordedSessions.length > 0 && (
        <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {recordedSessions.map((session) => (
            <article
              key={session.id}
              className="flex flex-col justify-between rounded-2xl border border-emerald-500/25 bg-white shadow-xs p-5 transition hover:border-emerald-400/50"
            >
              <div className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 uppercase">
                    Synchronized Replay Ready
                  </span>
                  <span className="font-mono text-[11px] text-slate-500">
                    {formatDuration(session.elapsed_seconds)}
                  </span>
                </div>

                <h3 className="text-base font-semibold text-slate-900">{session.title}</h3>
                <p className="text-xs text-slate-500">
                  {session.procedure_type.replace(/_/g, ' ')} •{' '}
                  {session.simulation_type.replace(/_/g, ' ')}
                </p>

                <div className="flex flex-wrap gap-2 text-[11px] text-slate-700">
                  <span className="rounded bg-white shadow-xs px-2 py-0.5">
                    {session.frames_captured_count} captured frames
                  </span>
                  <span className="rounded bg-white shadow-xs px-2 py-0.5">
                    {session.sampling_fps} FPS sample
                  </span>
                </div>
              </div>

              <div className="mt-4 space-y-2 border-t border-slate-200 pt-3">
                <button
                  type="button"
                  onClick={() => navigate(`/lessons/${session.recorded_video_id}`)}
                  className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-cyan-600 px-3 py-2 text-xs font-semibold text-white hover:bg-cyan-700"
                >
                  <PlayCircle className="h-4 w-4" />
                  Open Synchronized Replay
                </button>

                <div className="grid grid-cols-2 gap-2 text-[11px]">
                  <a
                    href={resolveMediaUrl(
                      `/api/v1/simulation/sessions/${session.id}/captions.vtt`,
                    )}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-slate-800 hover:bg-slate-100"
                  >
                    <FileText className="h-3.5 w-3.5 text-cyan-700" />
                    Captions (.vtt)
                  </a>

                  {hasFeature('combined_mp4_export') ? (
                    <a
                      href={resolveMediaUrl(
                        `/api/v1/simulation/sessions/${session.id}/export-combined`,
                      )}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center justify-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/12 px-2.5 py-1.5 font-medium text-emerald-800 hover:bg-emerald-500/20"
                    >
                      <Download className="h-3.5 w-3.5" />
                      Combined MP4
                    </a>
                  ) : (
                    <Link
                      to="/settings"
                      className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-slate-700 hover:bg-slate-100"
                    >
                      <Lock className="h-3 w-3" />
                      License Required
                    </Link>
                  )}
                </div>
              </div>
            </article>
          ))}
        </section>
      )}

      {unrecordedSessions.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white shadow-xs p-5">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Film className="h-4 w-4 text-slate-500" />
            Metadata-Only Simulation Sessions ({unrecordedSessions.length})
          </h3>
          <p className="mt-1 text-xs text-slate-500">
            These sessions captured frames, notes, or narration without saving a video recording.
          </p>
          <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {unrecordedSessions.slice(0, 6).map((s) => (
              <div
                key={s.id}
                className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50/60 px-3 py-2 text-xs"
              >
                <div className="min-w-0">
                  <p className="truncate font-medium text-slate-800">{s.title}</p>
                  <p className="text-[11px] text-slate-500">
                    <Clock className="mr-1 inline h-3 w-3" />
                    {formatDuration(s.elapsed_seconds)} • {s.status}
                  </p>
                </div>
                <Link
                  to="/simulation"
                  className="shrink-0 text-[11px] font-medium text-cyan-700 hover:underline"
                >
                  Inspect
                </Link>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
