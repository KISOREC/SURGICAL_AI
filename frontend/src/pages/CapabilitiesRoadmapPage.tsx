import { useQuery } from '@tanstack/react-query'
import {
  Activity,
  BookOpen,
  CheckCircle2,
  Clock,
  Cpu,
  FlaskConical,
  ShieldAlert,
} from 'lucide-react'
import { fetchHealth, fetchPhaseModels, fetchSimulationStatus } from '../lib/api'

const IMPLEMENTED_CAPABILITIES = [
  {
    name: 'Video Upload & FFmpeg Frame Processing',
    detail:
      'Chunked MP4/MOV upload with atomic staging, RFC 7233 HTTP 206 byte-range seeking, JPEG thumbnails, and presentation-timestamped frame strips.',
  },
  {
    name: 'Curriculum-Guided AI Surgical Instructor',
    detail:
      'RAG retrieval over cited surgical curriculum, 7-stage laparoscopic cholecystectomy narration scripts, and offline Windows SAPI5 WAV synthesis.',
  },
  {
    name: 'Evidence-Separated Educational Q&A',
    detail:
      'Answers explicitly distinguish Frame Extracted, Frame Inspected, AI Prediction, Educator Verified, and Cited Curriculum Knowledge.',
  },
  {
    name: 'Curriculum Self-Assessment Questions',
    detail:
      'Interactive 7-MCQ review with immediate rationales, cited textbook sections, progress tracking, and per-video persistence.',
  },
  {
    name: 'Live Webcam & Simulator Capture Studio',
    detail:
      'Browser MediaDevices camera selection, decoupled low-FPS frame sampling (drop-when-busy), duplicate prevention, and bounded session frame retention.',
  },
  {
    name: 'Local Session Recording & Live Narration Sync',
    detail:
      'Consent-gated browser MediaRecorder capture with pause/resume recovery plus live instructor WAV segments anchored to the shared simulation clock.',
  },
  {
    name: 'Post-Session Replay, Captions & Combined Export',
    detail:
      'Immutable original video playback locked to recorded WAV audio and WebVTT captions, with optional FFmpeg adelay/amix + mov_text MP4 bundling.',
  },
]

const EXPERIMENTAL_CAPABILITIES = [
  {
    name: 'OpenCV 2D ArUco Marker Tracking (DICT_4X4_50)',
    detail:
      'Detects normalized 2D image coordinates and marker IDs during live simulation. Uncalibrated 2D-only (calibrated_3d_pose=false); does not measure clinical depth or skill scores.',
  },
  {
    name: 'Optional Local Ollama LLM & Whisper Transcription',
    detail:
      'Architecture adapters exist for local Ollama (qwen2.5) and faster-whisper CPU transcription when installed on the host; falls back deterministically to grounded templates.',
  },
]

const PLANNED_CAPABILITIES = [
  {
    name: 'Validated Surgical Phase Recognition Checkpoint',
    detail:
      'Pure-PyTorch MobileNetV3-Small + MS-TCN inference adapter is wired cleanly and remains on standby until trained Cholec80 weights are installed in models/phase/.',
  },
  {
    name: 'Surgical Instrument Detection & Segmentation',
    detail:
      'CheckpointInstrumentAdapter validates manifest metadata and stays safely in standby until validated CholecT50 instrument weights are installed.',
  },
  {
    name: 'Automated Anatomical Structure Understanding',
    detail:
      'Direct visual localization of biliary and arterial structures requires validated surgical vision weights paired with faculty verification.',
  },
  {
    name: 'Educator Approval & Annotation Workflow (Stage 7.3)',
    detail:
      'Faculty review queue, formal approval badges, and signed institutional annotation export bundles.',
  },
  {
    name: 'Additional Surgical Specialties & Learning Analytics',
    detail:
      'Multi-procedure curricula beyond laparoscopic cholecystectomy and longitudinal cohort analytics dashboards.',
  },
]

export function CapabilitiesRoadmapPage() {
  const { data: health } = useQuery({ queryKey: ['health'], queryFn: fetchHealth })
  const { data: phaseOverview } = useQuery({
    queryKey: ['phase-models'],
    queryFn: fetchPhaseModels,
  })
  const { data: simStatus } = useQuery({
    queryKey: ['sim-status'],
    queryFn: fetchSimulationStatus,
  })

  const phaseAdapter = phaseOverview?.adapters[0]
  const instAdapter = simStatus?.instrument_adapter

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-slate-200 bg-white shadow-xs p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-2">
            <div className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/12 px-2.5 py-0.5 text-[11px] font-medium text-cyan-800">
              <BookOpen className="h-3.5 w-3.5" />
              Transparency, Documentation &amp; Product Roadmap
            </div>
            <h2 className="text-xl font-bold text-slate-900">
              Product Capabilities &amp; Architecture Boundary
            </h2>
            <p className="text-xs leading-relaxed text-slate-700">
              Surgical AI separates shipping functionality from experimental integrations and
              future model-checkpoint milestones. Automated visual clinical classification never
              fabricates detections when checkpoints are absent.
            </p>
          </div>
        </div>
      </section>

      {/* Live Local Diagnostics (Consolidated cleanly from scattered warnings) */}
      <section className="rounded-2xl border border-slate-200 bg-white shadow-xs p-5">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Activity className="h-4 w-4 text-cyan-600" />
          Live Local Runtime &amp; Checkpoint Diagnostics
        </h3>
        <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-4 text-xs">
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <p className="text-[11px] text-slate-500">API &amp; Database</p>
            <p className="mt-1 font-semibold text-emerald-700">
              {health ? `${health.status.toUpperCase()} • ${health.database_status}` : 'Checking...'}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <p className="text-[11px] text-slate-500">FFmpeg Media Engine</p>
            <p className="mt-1 font-semibold text-slate-900">
              {health?.ffmpeg_available ? 'Available (MP4/Frames/Export)' : 'Unavailable'}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <p className="text-[11px] text-slate-500">Phase Recognition Adapter</p>
            <p className="mt-1 font-semibold text-slate-800">
              {phaseAdapter?.ready ? 'Checkpoint Ready' : 'Standby (Checkpoint Required)'}
            </p>
            <p className="mt-1 line-clamp-2 text-[10px] text-slate-500">
              {phaseAdapter?.architecture ?? 'MobileNetV3-Small + MS-TCN'}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <p className="text-[11px] text-slate-500">Instrument Detection Adapter</p>
            <p className="mt-1 font-semibold text-slate-800">
              {instAdapter?.ready ? 'Checkpoint Ready' : 'Standby (Checkpoint Required)'}
            </p>
            <p className="mt-1 text-[10px] text-slate-500">
              {simStatus?.aruco_available
                ? `2D ArUco (${simStatus.aruco_dictionary}) Active`
                : 'ArUco Unavailable'}
            </p>
          </div>
        </div>
      </section>

      {/* Three Honest Pillars: Implemented, Experimental, Planned */}
      <div className="grid gap-6 lg:grid-cols-3">
        <section className="space-y-3 rounded-2xl border border-emerald-500/25 bg-white shadow-xs p-5">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-emerald-700">
              <CheckCircle2 className="h-4 w-4" />
              IMPLEMENTED
            </h3>
            <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
              {IMPLEMENTED_CAPABILITIES.length}
            </span>
          </div>
          <div className="space-y-3">
            {IMPLEMENTED_CAPABILITIES.map((item) => (
              <div
                key={item.name}
                className="rounded-xl border border-slate-200 bg-slate-50/60 p-3"
              >
                <p className="text-xs font-semibold text-slate-900">{item.name}</p>
                <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
                  {item.detail}
                </p>
              </div>
            ))}
          </div>
        </section>

        <section className="space-y-3 rounded-2xl border border-sky-500/25 bg-white shadow-xs p-5">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-sky-700">
              <FlaskConical className="h-4 w-4" />
              EXPERIMENTAL / NOT YET VALIDATED
            </h3>
            <span className="rounded bg-sky-500/15 px-2 py-0.5 text-[10px] font-semibold text-sky-700">
              {EXPERIMENTAL_CAPABILITIES.length}
            </span>
          </div>
          <div className="space-y-3">
            {EXPERIMENTAL_CAPABILITIES.map((item) => (
              <div
                key={item.name}
                className="rounded-xl border border-slate-200 bg-slate-50/60 p-3"
              >
                <p className="text-xs font-semibold text-slate-900">{item.name}</p>
                <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
                  {item.detail}
                </p>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-[11px] text-slate-700">
            <p className="flex items-center gap-1.5 font-semibold text-cyan-700">
              <ShieldAlert className="h-3.5 w-3.5" />
              Educational Safety Boundary
            </p>
            <p className="mt-1 text-slate-500">
              All simulation, ArUco tracking, and AI outputs are strictly educational and never
              compute clinical competency scores or surgical decisions.
            </p>
          </div>
        </section>

        <section className="space-y-3 rounded-2xl border border-slate-200 bg-white shadow-xs p-5">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
              <Clock className="h-4 w-4 text-slate-500" />
              PLANNED
            </h3>
            <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
              {PLANNED_CAPABILITIES.length}
            </span>
          </div>
          <div className="space-y-3">
            {PLANNED_CAPABILITIES.map((item) => (
              <div
                key={item.name}
                className="rounded-xl border border-slate-200 bg-slate-50/50 p-3"
              >
                <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-800">
                  <Cpu className="h-3 w-3 text-slate-500" />
                  {item.name}
                </p>
                <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
                  {item.detail}
                </p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  )
}
