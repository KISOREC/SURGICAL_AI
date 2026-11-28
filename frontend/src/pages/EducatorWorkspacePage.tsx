import { useQuery } from '@tanstack/react-query'
import {
  CheckCircle2,
  Clock,
  FileUp,
  GraduationCap,
  Layers,
  PlayCircle,
  ShieldCheck,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { fetchVideos, formatDuration } from '../lib/api'

const PLANNED_EDUCATOR_WORKFLOWS = [
  {
    title: 'Educator Approval & Sign-Off Queue',
    description:
      'Formal faculty sign-off, revision requests, and badge verification for trainee-submitted annotations and simulation summaries.',
    milestone: 'Planned — Stage 7.3 (Coming in a future release)',
  },
  {
    title: 'Verified Institutional Annotation Export',
    description:
      'Signed JSON / SCORM curriculum bundles combining educator-approved overlays, verified phase labels, and reference citations.',
    milestone: 'Planned — Stage 7.3 (Coming in a future release)',
  },
  {
    title: 'Multi-Reviewer Concordance & Rubric Analytics',
    description:
      'Cohort comparison across residency groups without automated black-box competency grading.',
    milestone: 'Planned — Post-v0.1 Roadmap',
  },
]

export function EducatorWorkspacePage() {
  const { data: videosData } = useQuery({
    queryKey: ['videos'],
    queryFn: fetchVideos,
  })
  const firstVideo = videosData?.items[0]

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-slate-200 bg-white shadow-xs p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl space-y-1.5">
            <div className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/12 px-2.5 py-0.5 text-[11px] font-medium text-cyan-800">
              <GraduationCap className="h-3.5 w-3.5" />
              Educator &amp; Authoring Workspace
            </div>
            <h2 className="text-xl font-bold text-slate-900">
              Implemented Authoring Tools &amp; Planned Review Roadmap
            </h2>
            <p className="text-xs leading-relaxed text-slate-500">
              Surgical AI cleanly distinguishes authoring features available today from faculty
              approval workflows scheduled for future milestones.
            </p>
          </div>
          <Link
            to="/capabilities"
            className="rounded-xl border border-slate-300 px-3 py-2 text-xs font-medium text-cyan-700 hover:bg-slate-100"
          >
            View Full Roadmap
          </Link>
        </div>
      </section>

      {/* Implemented Now */}
      <section className="space-y-3">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          Implemented Authoring Capabilities (Available Today)
        </h3>

        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-2xl border border-emerald-500/25 bg-white shadow-xs p-5">
            <div className="flex items-center justify-between">
              <h4 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <FileUp className="h-4 w-4 text-cyan-600" />
                Verified Phase Segment JSON Import
              </h4>
              <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 uppercase">
                Implemented
              </span>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-slate-500">
              Import educator-verified procedural phase segments inside any AI Learning Workspace
              to replace standby mode with structured phase labels and recommended pause points.
            </p>
            {firstVideo && (
              <Link
                to={`/lessons/${firstVideo.id}`}
                className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-cyan-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-cyan-700"
              >
                <PlayCircle className="h-3.5 w-3.5" />
                Open Workspace for {firstVideo.title}
              </Link>
            )}
          </div>

          <div className="rounded-2xl border border-emerald-500/25 bg-white shadow-xs p-5">
            <div className="flex items-center justify-between">
              <h4 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Layers className="h-4 w-4 text-cyan-600" />
                Normalized Visual Overlay Authoring
              </h4>
              <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 uppercase">
                Implemented
              </span>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-slate-500">
              Draw normalized <code className="text-cyan-700">[0..1]</code> focus regions,
              spotlight dimming boxes, arrows, and non-spatial uncertainty callouts using the
              Overlays tab in any lesson.
            </p>
            {firstVideo && (
              <p className="mt-4 text-[11px] text-slate-500">
                Current video duration:{' '}
                <span className="font-mono text-slate-800">
                  {formatDuration(firstVideo.duration_seconds)}
                </span>
              </p>
            )}
          </div>
        </div>
      </section>

      {/* Planned (Honestly labeled — never fake buttons) */}
      <section className="space-y-3">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Clock className="h-4 w-4 text-slate-500" />
          Planned Educator Workflows (Future Release)
        </h3>

        <div className="grid gap-4 md:grid-cols-3">
          {PLANNED_EDUCATOR_WORKFLOWS.map((item) => (
            <div
              key={item.title}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white/95 shadow-xs p-5"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h4 className="text-sm font-semibold text-slate-800">{item.title}</h4>
                  <span className="shrink-0 rounded border border-slate-300 bg-white shadow-xs px-2 py-0.5 text-[10px] font-semibold text-slate-500 uppercase">
                    Planned
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-500">
                  {item.description}
                </p>
              </div>
              <p className="mt-4 border-t border-slate-200 pt-3 text-[11px] font-medium text-slate-500">
                <ShieldCheck className="mr-1 inline h-3.5 w-3.5 text-slate-500" />
                {item.milestone}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
