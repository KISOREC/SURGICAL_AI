import { type FormEvent, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import {
  BookmarkPlus,
  CheckCircle2,
  Clock,
  Film,
  Layers,
  Trash2,
} from 'lucide-react'
import { createEvent, deleteEvent, formatDuration, resolveMediaUrl } from '../lib/api'
import { useLessonStore } from '../stores/useLessonStore'
import type { ExtractedFrame, SurgicalEvent } from '../types/video'

interface SurgicalTimelineProps {
  videoId: string
  durationSeconds: number
  frames: ExtractedFrame[]
  events: SurgicalEvent[]
}

export function SurgicalTimeline({
  videoId,
  durationSeconds,
  frames,
  events,
}: SurgicalTimelineProps) {
  const queryClient = useQueryClient()
  const { currentTime, requestSeek } = useLessonStore()
  const [noteTitle, setNoteTitle] = useState('')
  const [noteText, setNoteText] = useState('')
  const [showSampleEvents, setShowSampleEvents] = useState(false)
  const [failedFrameIds, setFailedFrameIds] = useState<Record<string, boolean>>({})

  const addNoteMutation = useMutation({
    mutationFn: () =>
      createEvent(videoId, {
        timestamp: Number(currentTime.toFixed(2)),
        title: noteTitle.trim() || undefined,
        note: noteText.trim(),
        event_type: 'study_note',
      }),
    onSuccess: () => {
      setNoteTitle('')
      setNoteText('')
      void queryClient.invalidateQueries({ queryKey: ['events', videoId] })
    },
  })

  const deleteNoteMutation = useMutation({
    mutationFn: (eventId: string) => deleteEvent(videoId, eventId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['events', videoId] })
    },
  })

  const handleAddNote = (e: FormEvent) => {
    e.preventDefault()
    if (!noteText.trim()) return
    addNoteMutation.mutate()
  }

  const effectiveDuration = Math.max(
    durationSeconds,
    ...frames.map((f) => f.timestamp_seconds),
    ...events.map((ev) => ev.timestamp),
    1,
  )

  const visibleEvents = showSampleEvents
    ? events
    : events.filter((ev) => ev.event_type !== 'frame_sample')

  const ingestionCount = events.filter((e) => e.event_type === 'video_ingestion').length
  const sampleCount = events.filter((e) => e.event_type === 'frame_sample').length
  const noteCount = events.filter((e) => e.verification_status === 'user_note').length
  const phaseCount = events.filter((e) => e.event_type === 'phase_prediction').length

  const playheadPercent = Math.min(
    100,
    Math.max(0, (currentTime / effectiveDuration) * 100),
  )

  return (
    <div className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-xs p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Layers className="h-4 w-4 text-cyan-600" />
          Timestamped Video Timeline
        </h2>

        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
          <span>{frames.length} extracted frames</span>
          <span>•</span>
          <span>
            {events.length} stored events ({ingestionCount} ingestion, {sampleCount}{' '}
            samples
            {phaseCount > 0 ? `, ${phaseCount} phases` : ''}
            {noteCount > 0 ? `, ${noteCount} notes` : ''})
          </span>
        </div>
      </div>

      {/* Interactive Timeline Track */}
      <div className="space-y-1.5">
        <div className="relative h-10 rounded-lg border border-slate-200 bg-slate-50 px-2">
          {/* Playhead */}
          <div
            className="pointer-events-none absolute top-0 bottom-0 z-20 w-0.5 bg-cyan-400"
            style={{ left: `${playheadPercent}%` }}
          />

          {/* Frame ticks */}
          {frames.map((frame) => {
            const leftPct = Math.min(
              99,
              Math.max(1, (frame.timestamp_seconds / effectiveDuration) * 100),
            )
            return (
              <button
                key={frame.id}
                type="button"
                onClick={() => requestSeek(frame.timestamp_seconds)}
                title={`Frame #${frame.frame_index} at ${formatDuration(frame.timestamp_seconds)}`}
                className="absolute top-1.5 h-2.5 w-1 -translate-x-1/2 rounded-full bg-slate-600 transition hover:bg-cyan-300"
                style={{ left: `${leftPct}%` }}
              />
            )
          })}

          {/* Event pins (notes, ingestion, future phases) */}
          {events
            .filter((ev) => ev.event_type !== 'frame_sample')
            .map((ev) => {
              const leftPct = Math.min(
                98,
                Math.max(2, (ev.timestamp / effectiveDuration) * 100),
              )
              const isUserNote = ev.verification_status === 'user_note'
              return (
                <button
                  key={ev.id}
                  type="button"
                  onClick={() => requestSeek(ev.timestamp)}
                  title={`${ev.event_type} at ${formatDuration(ev.timestamp)}`}
                  className={`absolute bottom-1.5 z-10 h-3.5 w-3.5 -translate-x-1/2 rounded-full border border-slate-950 transition hover:scale-125 ${
                    isUserNote ? 'bg-amber-400' : 'bg-emerald-400'
                  }`}
                  style={{ left: `${leftPct}%` }}
                />
              )
            })}
        </div>
        <div className="flex justify-between font-mono text-[11px] text-slate-500">
          <span>00:00</span>
          <span>Click any frame tick or event marker to jump playback</span>
          <span>{formatDuration(effectiveDuration)}</span>
        </div>
      </div>

      {/* Extracted Frames Strip */}
      {frames.length > 0 && (
        <div className="space-y-2">
          <h3 className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
            <Film className="h-3.5 w-3.5 text-cyan-600" />
            Extracted Timestamped Frames
          </h3>
          <div className="flex gap-2.5 overflow-x-auto pb-2">
            {frames.map((frame) => {
              const isNearCurrent = Math.abs(currentTime - frame.timestamp_seconds) < 1.2
              return (
                <button
                  key={frame.id}
                  type="button"
                  onClick={() => requestSeek(frame.timestamp_seconds)}
                  className={`group shrink-0 overflow-hidden rounded-lg border text-left transition ${
                    isNearCurrent
                      ? 'border-cyan-400 ring-1 ring-cyan-400/50'
                      : 'border-slate-200 hover:border-slate-600'
                  }`}
                >
                  {failedFrameIds[frame.id] ? (
                    <div className="flex h-16 w-28 flex-col items-center justify-center bg-slate-50 text-[10px] text-slate-500">
                      <Film className="mb-0.5 h-4 w-4 text-slate-600" />
                      <span>Frame unavailable</span>
                    </div>
                  ) : (
                    <img
                      src={resolveMediaUrl(frame.image_url)}
                      alt={`Frame at ${formatDuration(frame.timestamp_seconds)}`}
                      loading="lazy"
                      onError={() =>
                        setFailedFrameIds((prev) => ({ ...prev, [frame.id]: true }))
                      }
                      className="h-16 w-28 bg-black object-cover"
                    />
                  )}
                  <div className="bg-slate-50 px-2 py-1 font-mono text-[10px] text-slate-700 group-hover:text-cyan-700">
                    {formatDuration(frame.timestamp_seconds)} ({frame.timestamp_seconds.toFixed(1)}s)
                  </div>
                </button>
              )
            })}
          </div>
        </div>
      )}

      {/* Add Timestamped Note */}
      <form
        onSubmit={handleAddNote}
        className="space-y-2 rounded-lg border border-slate-200 bg-slate-50/60 p-3"
      >
        <div className="flex items-center justify-between text-xs">
          <span className="flex items-center gap-1.5 font-medium text-slate-800">
            <BookmarkPlus className="h-3.5 w-3.5 text-amber-400" />
            Add Study Note at {formatDuration(currentTime)}
          </span>
          <span className="font-mono text-[11px] text-slate-500">
            {currentTime.toFixed(2)}s
          </span>
        </div>

        <div className="grid gap-2 sm:grid-cols-3">
          <input
            type="text"
            value={noteTitle}
            onChange={(e) => setNoteTitle(e.target.value)}
            placeholder="Label (optional)"
            className="rounded border border-slate-300 bg-white shadow-xs px-2.5 py-1.5 text-xs text-slate-900 placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none"
          />
          <input
            type="text"
            value={noteText}
            onChange={(e) => setNoteText(e.target.value)}
            placeholder="Observation or study question at this timestamp..."
            className="rounded border border-slate-300 bg-white shadow-xs px-2.5 py-1.5 text-xs text-slate-900 placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none sm:col-span-2"
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={addNoteMutation.isPending || !noteText.trim()}
            className="rounded bg-amber-400 px-3 py-1 text-xs font-semibold text-slate-900 transition hover:bg-amber-300 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {addNoteMutation.isPending ? 'Saving...' : 'Save Note'}
          </button>
        </div>
      </form>

      {/* Structured Surgical Events List */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-medium text-slate-700">Structured Event Log</h3>
          <label className="flex cursor-pointer items-center gap-1.5 text-[11px] text-slate-500">
            <input
              type="checkbox"
              checked={showSampleEvents}
              onChange={(e) => setShowSampleEvents(e.target.checked)}
              className="accent-cyan-400"
            />
            Show individual frame sample events
          </label>
        </div>

        {visibleEvents.length === 0 ? (
          <p className="rounded-lg border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
            No timeline events yet. Click &ldquo;Process Video (FFmpeg)&rdquo; above to
            probe metadata and extract timestamped frames, or add a study note.
          </p>
        ) : (
          <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
            {visibleEvents.map((ev) => {
              const titleObs = ev.observations.find(
                (obs) => typeof obs.title === 'string',
              )?.title as string | undefined
              return (
                <div
                  key={ev.id}
                  className="flex items-start justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50/70 p-2.5 text-xs"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => requestSeek(ev.timestamp)}
                        className="inline-flex items-center gap-1 rounded bg-cyan-500/15 px-2 py-0.5 font-mono text-[11px] font-medium text-cyan-700 hover:bg-cyan-500/25"
                      >
                        <Clock className="h-3 w-3" />
                        {formatDuration(ev.timestamp)}
                      </button>
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-700">
                        {ev.event_type}
                      </span>
                      <span className="inline-flex items-center gap-1 text-[10px] text-emerald-600">
                        <CheckCircle2 className="h-3 w-3" />
                        {ev.verification_status}
                      </span>
                      <span className="text-[10px] text-slate-500">
                        {ev.model_name} ({ev.model_version})
                      </span>
                    </div>

                    {titleObs && (
                      <p className="font-medium text-amber-800">{titleObs}</p>
                    )}

                    {ev.educational_explanation && (
                      <p className="text-slate-700">{ev.educational_explanation}</p>
                    )}
                  </div>

                  {ev.verification_status === 'user_note' && (
                    <button
                      type="button"
                      onClick={() => deleteNoteMutation.mutate(ev.id)}
                      title="Delete note"
                      className="rounded p-1 text-slate-500 hover:text-rose-600"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
