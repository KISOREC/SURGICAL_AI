import { useEffect, useRef, useState } from 'react'
import {
  BookOpen,
  Download,
  FileText,
  Lock,
  Pause,
  Play,
  RotateCcw,
  Volume2,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { formatDuration, resolveMediaUrl } from '../lib/api'
import { useLicensing } from '../licensing/LicensingContext'
import { useLessonStore } from '../stores/useLessonStore'
import type {
  SimulationNarrationSegment,
  VideoSimulationSync,
} from '../types/simulation'

interface SyncedSimulationTrackPanelProps {
  syncData: VideoSimulationSync
  onActiveCaptionChange?: (
    caption: { title: string; text: string } | null,
  ) => void
}

function isAbortError(err: unknown): boolean {
  return (
    (err instanceof DOMException && err.name === 'AbortError') ||
    (err instanceof Error && err.name === 'AbortError')
  )
}

export function SyncedSimulationTrackPanel({
  syncData,
  onActiveCaptionChange,
}: SyncedSimulationTrackPanelProps) {
  const { hasFeature } = useLicensing()
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const pendingSeekRef = useRef<number | null>(null)
  const manualPreviewIdRef = useRef<string | null>(null)
  const { currentTime, isPlaying, playbackRate, requestSeek } = useLessonStore()

  const [syncEnabled, setSyncEnabled] = useState(true)
  const [showCaptions, setShowCaptions] = useState(true)
  const [activeSegId, setActiveSegId] = useState<string | null>(null)
  const [isManualPreviewing, setIsManualPreviewing] = useState(false)
  const [audioStatus, setAudioStatus] = useState<string | null>(null)

  const segments = syncData.narration_segments ?? []

  const getSegmentWindowEnd = (seg: SimulationNarrationSegment) => {
    if (seg.end_timestamp != null && seg.end_timestamp > seg.start_timestamp) {
      return seg.end_timestamp
    }
    return seg.start_timestamp + (seg.audio_duration_seconds ?? 4.0)
  }

  const matchedSegment = segments.find((seg) => {
    const endTs = getSegmentWindowEnd(seg)
    return currentTime >= seg.start_timestamp - 0.15 && currentTime <= endTs + 0.15
  })

  // Clear manual standalone preview once main video playback starts
  useEffect(() => {
    if (isPlaying && manualPreviewIdRef.current !== null) {
      manualPreviewIdRef.current = null
      setIsManualPreviewing(false)
    }
  }, [isPlaying])

  // Emit synchronized caption to video player
  useEffect(() => {
    if (!onActiveCaptionChange) return
    const manualSeg = manualPreviewIdRef.current
      ? segments.find((s) => s.id === manualPreviewIdRef.current)
      : undefined
    const captionSeg = matchedSegment ?? manualSeg
    if (showCaptions && captionSeg) {
      onActiveCaptionChange({
        title: captionSeg.title,
        text: captionSeg.script_text,
      })
    } else {
      onActiveCaptionChange(null)
    }
  }, [showCaptions, matchedSegment, isManualPreviewing, segments, onActiveCaptionChange])

  // Synchronize instructor audio stream with video clock, pause/resume, seek, and speed
  useEffect(() => {
    const el = audioRef.current
    if (!el || !syncEnabled) return

    el.playbackRate = playbackRate

    // Allow standalone individual-segment Replay while the video itself is paused
    if (!isPlaying && manualPreviewIdRef.current !== null) {
      return
    }

    if (!matchedSegment || !matchedSegment.audio_url) {
      if (!el.paused) el.pause()
      if (!matchedSegment) setActiveSegId(null)
      return
    }

    const segSrc = resolveMediaUrl(matchedSegment.audio_url)
    const offset = Math.max(0, currentTime - matchedSegment.start_timestamp)
    const maxAudioDur =
      matchedSegment.audio_duration_seconds ?? Number.POSITIVE_INFINITY

    if (el.src !== segSrc) {
      pendingSeekRef.current = offset
      el.src = segSrc
      setActiveSegId(matchedSegment.id)
    } else if (
      el.readyState >= 1 &&
      Math.abs(el.currentTime - offset) > 0.75 &&
      offset < maxAudioDur
    ) {
      el.currentTime = offset
    }

    if (isPlaying && offset < maxAudioDur) {
      if (el.paused) {
        void el.play().catch((err: unknown) => {
          if (!isAbortError(err)) {
            setAudioStatus(
              'Browser blocked synced audio autoplay; click Replay Segment or Play Video.',
            )
          }
        })
      }
    } else if (!el.paused) {
      el.pause()
    }
  }, [currentTime, isPlaying, playbackRate, syncEnabled, matchedSegment])

  useEffect(() => {
    const audioEl = audioRef.current
    return () => {
      if (audioEl) {
        audioEl.pause()
        audioEl.removeAttribute('src')
        audioEl.load()
      }
      onActiveCaptionChange?.(null)
    }
  }, [onActiveCaptionChange])

  const jumpAndReplaySegment = (seg: SimulationNarrationSegment) => {
    setAudioStatus(null)
    setActiveSegId(seg.id)
    if (!isPlaying) {
      manualPreviewIdRef.current = seg.id
      setIsManualPreviewing(true)
    }
    requestSeek(seg.start_timestamp)
    if (seg.audio_url && audioRef.current) {
      const el = audioRef.current
      const segSrc = resolveMediaUrl(seg.audio_url)
      pendingSeekRef.current = 0
      if (el.src !== segSrc) {
        el.src = segSrc
      } else if (el.readyState >= 1) {
        el.currentTime = 0
      }
      el.playbackRate = playbackRate
      void el.play().catch((err: unknown) => {
        if (!isAbortError(err)) {
          setAudioStatus('Unable to play WAV narration audio in browser.')
        }
      })
    }
  }

  return (
    <div className="space-y-3 rounded-xl border border-emerald-500/30 bg-slate-900 p-4 text-xs">
      <audio
        ref={audioRef}
        onLoadedMetadata={() => {
          const el = audioRef.current
          if (el && pendingSeekRef.current !== null) {
            const target = pendingSeekRef.current
            pendingSeekRef.current = null
            if (Number.isFinite(el.duration) && target < el.duration) {
              el.currentTime = target
            }
          }
        }}
        onEnded={() => {
          manualPreviewIdRef.current = null
          setIsManualPreviewing(false)
        }}
        onError={() => {
          manualPreviewIdRef.current = null
          setIsManualPreviewing(false)
          setAudioStatus('Audio WAV unavailable on disk; synchronized captions remain active.')
        }}
        className="hidden"
      />

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-emerald-300">
            POST-SESSION LEARNING MODE
          </span>
          <h2 className="mt-1 flex items-center gap-1.5 text-sm font-semibold text-white">
            <Volume2 className="h-4 w-4 text-emerald-400" />
            Synchronized Live Simulation Narration
          </h2>
        </div>
      </div>

      <p className="text-[11px] leading-relaxed text-slate-300">
        Original camera video stream is preserved untouched. Instructor audio and
        captions play in sync with video time, pause/resume together, and match{' '}
        <span className="font-mono text-cyan-300">{playbackRate}x</span> speed.
      </p>

      <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-300">
        <label className="flex cursor-pointer items-center gap-1.5">
          <input
            type="checkbox"
            checked={syncEnabled}
            onChange={(e) => {
              const checked = e.target.checked
              setSyncEnabled(checked)
              if (!checked && audioRef.current) {
                manualPreviewIdRef.current = null
                setIsManualPreviewing(false)
                audioRef.current.pause()
              }
            }}
            className="accent-emerald-400"
          />
          Sync audio with video
        </label>

        <label className="flex cursor-pointer items-center gap-1.5">
          <input
            type="checkbox"
            checked={showCaptions}
            onChange={(e) => setShowCaptions(e.target.checked)}
            className="accent-cyan-400"
          />
          Show synced captions
        </label>
      </div>

      {audioStatus && (
        <p className="rounded border border-amber-500/30 bg-amber-500/10 px-2.5 py-1.5 text-[11px] text-amber-200">
          {audioStatus}
        </p>
      )}

      {matchedSegment && (
        <div className="space-y-1 rounded-lg border border-cyan-500/40 bg-slate-950 p-2.5 text-[11px]">
          <div className="flex items-center justify-between text-[10px] text-cyan-300">
            <span className="font-semibold uppercase">
              Active @ {formatDuration(currentTime)} • {matchedSegment.title}
            </span>
            <span className="font-mono">
              {formatDuration(matchedSegment.start_timestamp)}–
              {formatDuration(getSegmentWindowEnd(matchedSegment))}
            </span>
          </div>
          <p className="text-slate-200">{matchedSegment.script_text}</p>
        </div>
      )}

      {segments.length === 0 ? (
        <p className="rounded border border-dashed border-slate-800 p-3 text-[11px] text-slate-400">
          No live instructor narration segments were logged during this simulation recording.
          You can generate a standalone structured lesson below.
        </p>
      ) : (
        <div className="max-h-48 space-y-1.5 overflow-y-auto pr-1">
          {segments.map((seg) => {
            const isCurrent =
              matchedSegment?.id === seg.id || activeSegId === seg.id
            return (
              <div
                key={seg.id}
                className={`rounded-lg border p-2 text-[11px] transition ${
                  isCurrent
                    ? 'border-emerald-400/60 bg-emerald-500/10'
                    : 'border-slate-800 bg-slate-950/60'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => jumpAndReplaySegment(seg)}
                    className="flex items-center gap-1.5 text-left font-medium text-white hover:text-cyan-300"
                  >
                    {isCurrent && (isPlaying || isManualPreviewing) ? (
                      <Pause className="h-3 w-3 text-emerald-300" />
                    ) : (
                      <Play className="h-3 w-3 text-cyan-300" />
                    )}
                    {seg.title}
                  </button>
                  <span className="font-mono text-[10px] text-emerald-300">
                    {formatDuration(seg.start_timestamp)}–
                    {formatDuration(getSegmentWindowEnd(seg))}
                  </span>
                </div>
                <p className="mt-1 line-clamp-2 text-slate-400">{seg.script_text}</p>
                <div className="mt-1 flex items-center justify-between text-[10px] text-slate-500">
                  <span>{seg.teaching_mode} • {seg.audio_url ? 'WAV audio stored' : 'Transcript only'}</span>
                  <button
                    type="button"
                    onClick={() => jumpAndReplaySegment(seg)}
                    className="inline-flex items-center gap-1 text-cyan-300 hover:underline"
                  >
                    <RotateCcw className="h-2.5 w-2.5" />
                    Replay
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {syncData.summary && (
        <div className="space-y-1 rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 text-[11px]">
          <p className="flex items-center gap-1 font-semibold text-white">
            <BookOpen className="h-3.5 w-3.5 text-indigo-400" />
            Simulation Learning Summary
          </p>
          <p className="text-slate-300">{syncData.summary.educational_learning_summary}</p>
          <p className="text-[10px] text-amber-300/90">
            {syncData.summary.competency_score_notice}
          </p>
        </div>
      )}

      <div className="flex flex-wrap gap-2 pt-1">
        {syncData.captions_vtt_url && (
          <a
            href={resolveMediaUrl(syncData.captions_vtt_url)}
            download
            className="inline-flex items-center gap-1 rounded border border-slate-700 px-2.5 py-1 text-[11px] text-slate-300 hover:bg-slate-800"
          >
            <FileText className="h-3 w-3" />
            Captions (.vtt)
          </a>
        )}
        {syncData.combined_export_url &&
          (hasFeature('combined_mp4_export') ? (
            <a
              href={resolveMediaUrl(syncData.combined_export_url)}
              download
              className="inline-flex items-center gap-1 rounded border border-cyan-500/40 px-2.5 py-1 text-[11px] text-cyan-300 hover:bg-cyan-500/10"
            >
              <Download className="h-3 w-3" />
              Export Combined MP4
            </a>
          ) : (
            <Link
              to="/license"
              className="inline-flex items-center gap-1 rounded border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-[11px] text-amber-200 hover:bg-amber-500/20"
              title="Combined MP4 export requires an Activated License Key"
            >
              <Lock className="h-3 w-3" />
              Combined MP4 (Requires Activated Key)
            </Link>
          ))}
      </div>
    </div>
  )
}
