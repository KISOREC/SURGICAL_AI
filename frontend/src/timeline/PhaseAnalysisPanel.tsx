import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  FileUp,
  Info,
  ShieldAlert,
} from 'lucide-react'
import {
  analyzeVideoPhases,
  fetchPhaseModels,
  formatDuration,
  importVerifiedPhases,
} from '../lib/api'
import { useLessonStore } from '../stores/useLessonStore'
import type { PhaseAnalysisResponse, SurgicalEvent } from '../types/video'

interface PhaseAnalysisPanelProps {
  videoId: string
  durationSeconds: number
  events: SurgicalEvent[]
}

export function PhaseAnalysisPanel({
  videoId,
  durationSeconds,
  events,
}: PhaseAnalysisPanelProps) {
  const queryClient = useQueryClient()
  const { currentTime, requestSeek } = useLessonStore()
  const [lastResult, setLastResult] = useState<PhaseAnalysisResponse | null>(null)
  const [showImport, setShowImport] = useState(false)
  const [importJson, setImportJson] = useState(
    JSON.stringify(
      [
        { phase_label: 'preparation', start_timestamp: 0, end_timestamp: 10 },
        {
          phase_label: 'calot_triangle_dissection',
          start_timestamp: 10,
          end_timestamp: 25,
        },
      ],
      null,
      2,
    ),
  )
  const [importError, setImportError] = useState<string | null>(null)

  const { data: overview } = useQuery({
    queryKey: ['phase-models'],
    queryFn: fetchPhaseModels,
  })

  const analyzeMutation = useMutation({
    mutationFn: () => analyzeVideoPhases(videoId),
    onSuccess: (res) => {
      setLastResult(res)
      void queryClient.invalidateQueries({ queryKey: ['events', videoId] })
    },
  })

  const importMutation = useMutation({
    mutationFn: () => {
      const parsed = JSON.parse(importJson) as Array<{
        phase_label: string
        start_timestamp: number
        end_timestamp: number
        source?: string
        note?: string
      }>
      if (!Array.isArray(parsed) || parsed.length === 0) {
        throw new Error('Provide a non-empty JSON array of phase segments.')
      }
      return importVerifiedPhases(videoId, parsed)
    },
    onSuccess: (res) => {
      setImportError(null)
      setShowImport(false)
      setLastResult(res)
      void queryClient.invalidateQueries({ queryKey: ['events', videoId] })
    },
    onError: (err: unknown) => {
      setImportError(
        err instanceof Error ? err.message : 'Invalid JSON phase annotation payload.',
      )
    },
  })

  const primaryAdapter = overview?.adapters[0]
  const taxonomyMap = new Map(
    (overview?.taxonomy ?? []).map((item) => [item.id, item]),
  )

  const phaseEvents = events.filter((ev) => ev.event_type === 'phase_prediction')
  const effectiveDuration = Math.max(
    durationSeconds,
    ...phaseEvents.map((ev) => ev.timestamp + (ev.duration_seconds ?? 0)),
    1,
  )

  const activePhase = phaseEvents.find((ev) => {
    const end = ev.timestamp + (ev.duration_seconds ?? 0)
    return currentTime >= ev.timestamp && currentTime <= end
  })

  return (
    <div className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-xs p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <BrainCircuit className="h-4 w-4 text-cyan-600" />
            Surgical Phase Timeline
          </h2>
          {primaryAdapter && (
            <p className="mt-0.5 text-[11px] text-slate-500">
              Adapter: <span className="font-mono">{primaryAdapter.adapter_name}</span> •{' '}
              {primaryAdapter.architecture}
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {primaryAdapter && (
            <span
              className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] ${
                primaryAdapter.ready
                  ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700'
                  : 'border-amber-500/30 bg-amber-500/10 text-amber-700'
              }`}
            >
              {primaryAdapter.ready ? (
                <CheckCircle2 className="h-3 w-3" />
              ) : (
                <AlertCircle className="h-3 w-3" />
              )}
              {primaryAdapter.ready ? 'Checkpoint Ready' : 'Checkpoint Required'}
            </span>
          )}

          <button
            type="button"
            onClick={() => analyzeMutation.mutate()}
            disabled={analyzeMutation.isPending}
            className="rounded-lg bg-cyan-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-cyan-700 disabled:opacity-50"
          >
            {analyzeMutation.isPending ? 'Analyzing...' : 'Run Phase Analysis'}
          </button>

          <button
            type="button"
            onClick={() => setShowImport((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-800 transition hover:bg-slate-100"
          >
            <FileUp className="h-3.5 w-3.5" />
            Import Verified Phases
          </button>
        </div>
      </div>

      {primaryAdapter && !primaryAdapter.ready && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs text-slate-700">
          <span>
            Automated phase recognition is in <strong className="text-slate-900">standby</strong>{' '}
            (no trained checkpoint installed). You can inspect frames below or import verified
            phase segments.
          </span>
          <a href="/capabilities" className="font-medium text-cyan-700 hover:underline">
            Capabilities →
          </a>
        </div>
      )}

      {lastResult && (
        <div
          className={`flex items-start gap-2 rounded-lg border p-3 text-xs ${
            lastResult.model_status === 'completed'
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-800'
              : 'border-amber-500/30 bg-amber-500/10 text-amber-800'
          }`}
        >
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <div>
            <p>{lastResult.message}</p>
            {lastResult.latency_ms != null && lastResult.latency_ms > 0 && (
              <p className="mt-0.5 font-mono text-[11px] opacity-80">
                Measured latency: {lastResult.latency_ms} ms ({lastResult.device})
              </p>
            )}
          </div>
        </div>
      )}

      {showImport && (
        <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50/70 p-3">
          <p className="text-xs font-medium text-slate-800">
            Import Human/Dataset Verified Phase Segments (JSON)
          </p>
          <textarea
            rows={5}
            value={importJson}
            onChange={(e) => setImportJson(e.target.value)}
            className="w-full rounded border border-slate-300 bg-white shadow-xs p-2 font-mono text-xs text-slate-800 focus:border-cyan-500 focus:outline-none"
          />
          {importError && <p className="text-xs text-rose-700">{importError}</p>}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowImport(false)}
              className="rounded border border-slate-300 px-3 py-1 text-xs text-slate-700"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={() => importMutation.mutate()}
              disabled={importMutation.isPending}
              className="rounded bg-emerald-600 px-3 py-1 text-xs font-semibold text-white hover:bg-emerald-700"
            >
              {importMutation.isPending ? 'Importing...' : 'Save Verified Phases'}
            </button>
          </div>
        </div>
      )}

      {phaseEvents.length > 0 ? (
        <div className="space-y-3">
          {/* Proportional Phase Bar */}
          <div className="flex h-8 w-full overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
            {phaseEvents.map((ev) => {
              const label = ev.phase?.label ?? 'unknown'
              const def = taxonomyMap.get(label)
              const segDur = Math.max(ev.duration_seconds ?? 1, 0.5)
              const widthPct = Math.max(4, (segDur / effectiveDuration) * 100)
              const isActive = activePhase?.id === ev.id
              return (
                <button
                  key={ev.id}
                  type="button"
                  onClick={() => requestSeek(ev.timestamp)}
                  title={`${def?.display_name ?? label} (${formatDuration(ev.timestamp)})`}
                  style={{
                    width: `${widthPct}%`,
                    backgroundColor: def?.color ?? '#64748b',
                  }}
                  className={`flex h-full items-center justify-center truncate px-1.5 text-[10px] font-semibold text-slate-900 transition hover:brightness-110 ${
                    isActive ? 'ring-2 ring-white ring-inset' : 'opacity-85'
                  }`}
                >
                  {def?.display_name ?? label}
                </button>
              )
            })}
          </div>

          {activePhase && (
            <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-slate-900">
                  Current Phase:{' '}
                  {taxonomyMap.get(activePhase.phase?.label ?? '')?.display_name ??
                    activePhase.phase?.label}
                </span>
                <div className="flex items-center gap-2">
                  {activePhase.phase?.confidence != null && (
                    <span className="font-mono text-[11px] text-cyan-700">
                      Confidence: {(activePhase.phase.confidence * 100).toFixed(0)}%
                    </span>
                  )}
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                      activePhase.verification_status === 'verified_annotation'
                        ? 'bg-emerald-500/20 text-emerald-700'
                        : 'bg-amber-500/20 text-amber-700'
                    }`}
                  >
                    {activePhase.verification_status}
                  </span>
                </div>
              </div>
              {activePhase.educational_explanation && (
                <p className="mt-1.5 text-slate-700">
                  {activePhase.educational_explanation}
                </p>
              )}
              {activePhase.phase?.confidence != null &&
                activePhase.phase.confidence < 0.6 && (
                  <p className="mt-1.5 flex items-center gap-1 text-[11px] text-amber-700">
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Low-confidence prediction — verify visually before drawing conclusions.
                  </p>
                )}
            </div>
          )}
        </div>
      ) : (
        <div className="rounded-lg border border-dashed border-slate-200 p-3 text-xs text-slate-500">
          No surgical phase segments recorded for this video yet. Run phase analysis with a
          compatible checkpoint in <span className="font-mono">models/phase/</span> or
          import verified phase annotations.
        </div>
      )}
    </div>
  )
}
