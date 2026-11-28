import { type FormEvent, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Clock,
  Crosshair,
  Eye,
  EyeOff,
  Layers,
  Sparkles,
  Trash2,
} from 'lucide-react'
import {
  createAnnotation,
  deleteAnnotation,
  formatDuration,
  syncEducationalCallouts,
} from '../lib/api'
import { useLessonStore } from '../stores/useLessonStore'
import type {
  AnnotationCategory,
  AnnotationType,
  VideoAnnotation,
} from '../types/video'

interface AnnotationStudioPanelProps {
  videoId: string
  annotations: VideoAnnotation[]
  showOverlays: boolean
  onToggleOverlays: () => void
  allowDimming: boolean
  onToggleDimming: () => void
  showZoomPanel: boolean
  onToggleZoomPanel: () => void
  authoringMode: boolean
  onToggleAuthoringMode: () => void
  pickedRegion: { x: number; y: number; width?: number; height?: number } | null
}

export function AnnotationStudioPanel({
  videoId,
  annotations,
  showOverlays,
  onToggleOverlays,
  allowDimming,
  onToggleDimming,
  showZoomPanel,
  onToggleZoomPanel,
  authoringMode,
  onToggleAuthoringMode,
  pickedRegion,
}: AnnotationStudioPanelProps) {
  const queryClient = useQueryClient()
  const { currentTime, requestSeek } = useLessonStore()

  const [type, setType] = useState<AnnotationType>('arrow')
  const [category, setCategory] = useState<AnnotationCategory>('anatomy')
  const [label, setLabel] = useState('')
  const [explanation, setExplanation] = useState('')
  const [duration, setDuration] = useState(5)
  const [dimBackground, setDimBackground] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const syncMutation = useMutation({
    mutationFn: () => syncEducationalCallouts(videoId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['annotations', videoId] })
    },
  })

  const createMutation = useMutation({
    mutationFn: () => {
      const target =
        type === 'callout'
          ? null
          : {
              x: pickedRegion?.x ?? 0.5,
              y: pickedRegion?.y ?? 0.5,
              width:
                type === 'box' || type === 'zoom_panel'
                  ? pickedRegion?.width ?? 0.24
                  : undefined,
              height:
                type === 'box' || type === 'zoom_panel'
                  ? pickedRegion?.height ?? 0.24
                  : undefined,
            }

      return createAnnotation(videoId, {
        timestamp: Number(currentTime.toFixed(2)),
        duration,
        type,
        category,
        target,
        label: label.trim(),
        explanation: explanation.trim() || undefined,
        source: type === 'callout' ? 'educator_callout' : 'verified_annotation',
        confidence: 1.0,
        dim_background: dimBackground,
        zoom_factor: 2.0,
      })
    },
    onSuccess: () => {
      setLabel('')
      setExplanation('')
      setFormError(null)
      if (authoringMode) onToggleAuthoringMode()
      void queryClient.invalidateQueries({ queryKey: ['annotations', videoId] })
    },
    onError: (err: unknown) => {
      setFormError(
        err instanceof Error ? err.message : 'Unable to save visual annotation.',
      )
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => deleteAnnotation(videoId, id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['annotations', videoId] })
    },
  })

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    if (!label.trim()) {
      setFormError('Enter an educational label for the annotation.')
      return
    }
    if (type !== 'callout' && !pickedRegion) {
      setFormError(
        'Enable "Pick Coordinates on Video" and click/drag on the frame first, or select "callout".',
      )
      return
    }
    createMutation.mutate()
  }

  return (
    <div className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-xs p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Layers className="h-4 w-4 text-cyan-600" />
            Visual Highlighting &amp; Annotations
          </h2>
          <p className="mt-0.5 text-[11px] text-slate-500">
            Overlays originate strictly from verified coordinates, CV detections, or
            non-spatial callouts (never LLM-invented boxes).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            type="button"
            onClick={onToggleOverlays}
            className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 ${
              showOverlays
                ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-700'
                : 'border-slate-300 text-slate-500'
            }`}
          >
            {showOverlays ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
            Overlays
          </button>

          <button
            type="button"
            onClick={onToggleDimming}
            className={`rounded-lg border px-2.5 py-1 ${
              allowDimming
                ? 'border-indigo-500/40 bg-indigo-500/15 text-indigo-700'
                : 'border-slate-300 text-slate-500'
            }`}
          >
            Spotlight Dimming
          </button>

          <button
            type="button"
            onClick={onToggleZoomPanel}
            className={`rounded-lg border px-2.5 py-1 ${
              showZoomPanel
                ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-700'
                : 'border-slate-300 text-slate-500'
            }`}
          >
            Zoom Panel
          </button>

          <button
            type="button"
            onClick={() => syncMutation.mutate()}
            disabled={syncMutation.isPending}
            title="Create non-spatial text callouts from verified/detected phase events (or localization-unavailable notice)"
            className="inline-flex items-center gap-1 rounded-lg bg-amber-400 px-2.5 py-1 font-semibold text-slate-900 hover:bg-amber-300 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {syncMutation.isPending ? 'Syncing...' : 'Sync Event Callouts'}
          </button>
        </div>
      </div>

      {/* Educator Verified Annotation Authoring */}
      <form
        onSubmit={handleSubmit}
        className="space-y-2.5 rounded-lg border border-slate-200 bg-slate-50/60 p-3 text-xs"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-medium text-slate-800">
            Add Verified Overlay at {formatDuration(currentTime)}
          </span>
          <button
            type="button"
            onClick={onToggleAuthoringMode}
            className={`inline-flex items-center gap-1 rounded px-2.5 py-1 text-[11px] font-semibold transition ${
              authoringMode
                ? 'bg-cyan-400 text-white'
                : 'border border-cyan-500/40 text-cyan-700 hover:bg-cyan-500/10'
            }`}
          >
            <Crosshair className="h-3.5 w-3.5" />
            {authoringMode ? 'Picking on Video...' : 'Pick Coordinates on Video'}
          </button>
        </div>

        {pickedRegion && (
          <p className="font-mono text-[11px] text-emerald-700">
            Captured normalized target: x={pickedRegion.x}, y={pickedRegion.y}
            {pickedRegion.width ? `, w=${pickedRegion.width}, h=${pickedRegion.height}` : ''}
          </p>
        )}

        <div className="grid gap-2 sm:grid-cols-4">
          <select
            value={type}
            onChange={(e) => setType(e.target.value as AnnotationType)}
            className="rounded border border-slate-300 bg-white shadow-xs px-2 py-1.5 text-slate-900"
          >
            <option value="arrow">Arrow</option>
            <option value="box">Bounding Box</option>
            <option value="zoom_panel">Zoom Panel</option>
            <option value="label">Label</option>
            <option value="callout">Uncertainty Callout</option>
          </select>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value as AnnotationCategory)}
            className="rounded border border-slate-300 bg-white shadow-xs px-2 py-1.5 text-slate-900"
          >
            <option value="anatomy">Anatomy</option>
            <option value="instrument">Instrument</option>
            <option value="region">Region</option>
            <option value="safety_callout">Safety Callout</option>
          </select>

          <input
            type="number"
            min={1}
            max={60}
            value={duration}
            onChange={(e) => setDuration(Number(e.target.value))}
            className="rounded border border-slate-300 bg-white shadow-xs px-2 py-1.5 text-slate-900"
            title="Duration (seconds)"
          />

          <label className="flex items-center gap-1.5 text-[11px] text-slate-700">
            <input
              type="checkbox"
              checked={dimBackground}
              onChange={(e) => setDimBackground(e.target.checked)}
              className="accent-cyan-400"
            />
            Dim surrounding area
          </label>
        </div>

        <div className="grid gap-2 sm:grid-cols-2">
          <input
            type="text"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            placeholder="Label (e.g., Hepatocystic Triangle Region)"
            className="rounded border border-slate-300 bg-white shadow-xs px-2.5 py-1.5 text-slate-900 placeholder:text-slate-500"
          />
          <input
            type="text"
            value={explanation}
            onChange={(e) => setExplanation(e.target.value)}
            placeholder="Educational explanation (optional)"
            className="rounded border border-slate-300 bg-white shadow-xs px-2.5 py-1.5 text-slate-900 placeholder:text-slate-500"
          />
        </div>

        {formError && <p className="text-[11px] text-rose-700">{formError}</p>}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={createMutation.isPending}
            className="rounded bg-cyan-600 px-3 py-1 font-semibold text-white hover:bg-cyan-700 disabled:opacity-50"
          >
            {createMutation.isPending ? 'Saving...' : 'Save Overlay'}
          </button>
        </div>
      </form>

      {/* Annotation Timeline List */}
      {annotations.length > 0 && (
        <div className="max-h-48 space-y-1.5 overflow-y-auto pr-1">
          {annotations.map((ann) => (
            <div
              key={ann.id}
              className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50/60 px-2.5 py-1.5 text-xs"
            >
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => requestSeek(ann.timestamp)}
                  className="inline-flex items-center gap-1 rounded bg-cyan-500/15 px-2 py-0.5 font-mono text-[11px] text-cyan-700 hover:bg-cyan-500/25"
                >
                  <Clock className="h-3 w-3" />
                  {formatDuration(ann.timestamp)}
                </button>
                <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-700">
                  {ann.type}
                </span>
                <span className="font-medium text-slate-900">{ann.label}</span>
                <span className="text-[10px] text-slate-500">({ann.source})</span>
              </div>
              <button
                type="button"
                onClick={() => deleteMutation.mutate(ann.id)}
                title="Delete annotation"
                className="rounded p-1 text-slate-500 hover:text-rose-600"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
