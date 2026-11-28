import { useEffect, useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import {
  AlertTriangle,
  BookOpen,
  Pause,
  PauseCircle,
  Play,
  RotateCcw,
  Sparkles,
  Video,
  Volume2,
} from 'lucide-react'
import { formatDuration, generateLesson, resolveMediaUrl } from '../lib/api'
import { useLicensing } from '../licensing/LicensingContext'
import { useLessonStore } from '../stores/useLessonStore'
import type { LessonOverview, NarrationSegment } from '../types/video'

const NARRATION_SPEEDS = [0.75, 1, 1.25, 1.5]

export function NarrationPlayerPanel({
  videoId,
  lesson,
}: {
  videoId: string
  lesson: LessonOverview | undefined
}) {
  const queryClient = useQueryClient()
  const { hasFeature } = useLicensing()
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const { currentTime, requestSeek } = useLessonStore()

  const [activeSegmentId, setActiveSegmentId] = useState<string | null>(null)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [narrationRate, setNarrationRate] = useState(1)
  const [syncWithVideo, setSyncWithVideo] = useState(true)
  const [autoAdvance, setAutoAdvance] = useState(true)
  const [audioPlaybackError, setAudioPlaybackError] = useState<string | null>(null)

  const generateMutation = useMutation({
    mutationFn: () =>
      generateLesson(videoId, { synthesize_audio: true, use_ollama: true }),
    onSuccess: (created) => {
      setAudioPlaybackError(null)
      queryClient.setQueryData(['lesson', videoId], created)
      if (created.segments.length > 0) {
        setActiveSegmentId(created.segments[0].id)
      }
    },
  })

  const segments = lesson?.segments ?? []

  // Only auto-sync with segments that represent actual video timestamps
  useEffect(() => {
    if (!syncWithVideo || segments.length === 0) return
    const timed = segments.filter(
      (s) => s.is_video_timestamped && s.segment_type !== 'end_summary',
    )
    if (timed.length === 0) return
    let match = timed[0]
    for (const seg of timed) {
      if (seg.timestamp <= currentTime + 0.2) {
        match = seg
      }
    }
    if (match && !isSpeaking) {
      setActiveSegmentId(match.id)
    }
  }, [currentTime, segments, syncWithVideo, isSpeaking])

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.playbackRate = narrationRate
    }
  }, [narrationRate])

  useEffect(() => {
    const audioEl = audioRef.current
    return () => {
      if (audioEl) {
        audioEl.pause()
        audioEl.removeAttribute('src')
        audioEl.load()
      }
    }
  }, [])

  const activeSegment: NarrationSegment | undefined =
    segments.find((s) => s.id === activeSegmentId) ?? segments[0]

  const playSegmentAudio = (segment: NarrationSegment) => {
    setActiveSegmentId(segment.id)
    setAudioPlaybackError(null)
    if (segment.is_video_timestamped) {
      requestSeek(segment.timestamp)
    }
    if (!segment.audio_url || !audioRef.current) return
    const el = audioRef.current
    const src = resolveMediaUrl(segment.audio_url)
    if (el.src !== src) {
      el.src = src
    }
    el.playbackRate = narrationRate
    void el.play().catch((err: unknown) => {
      if (!(err instanceof DOMException && err.name === 'AbortError')) {
        setAudioPlaybackError(
          'Browser blocked or failed audio playback. Click Play Narration again.',
        )
      }
    })
  }

  const toggleAudio = () => {
    const el = audioRef.current
    if (!el || !activeSegment?.audio_url) return
    setAudioPlaybackError(null)
    if (el.paused) {
      const src = resolveMediaUrl(activeSegment.audio_url)
      if (el.src !== src) {
        el.src = src
      }
      el.playbackRate = narrationRate
      void el.play().catch((err: unknown) => {
        if (!(err instanceof DOMException && err.name === 'AbortError')) {
          setAudioPlaybackError('Unable to play narration audio stream.')
        }
      })
    } else {
      el.pause()
    }
  }

  const replayAudio = () => {
    const el = audioRef.current
    if (!el || !activeSegment?.audio_url) return
    setAudioPlaybackError(null)
    el.currentTime = 0
    el.playbackRate = narrationRate
    void el.play().catch((err: unknown) => {
      if (!(err instanceof DOMException && err.name === 'AbortError')) {
        setAudioPlaybackError('Unable to replay narration audio stream.')
      }
    })
  }

  const videoGroundedSegments = segments.filter((s) => s.is_video_timestamped)
  const curriculumSegments = segments.filter((s) => !s.is_video_timestamped)

  return (
    <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
            <Sparkles className="h-4 w-4 text-cyan-400" />
            AI Surgical Instructor &amp; Narration
          </h2>
          {lesson && segments.length > 0 && (
            <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400">
              <span
                className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                  lesson.teaching_mode === 'video_grounded'
                    ? 'bg-emerald-500/15 text-emerald-300'
                    : 'bg-indigo-500/20 text-indigo-300'
                }`}
              >
                {lesson.teaching_mode === 'video_grounded'
                  ? 'Video-Grounded Mode'
                  : 'Curriculum-Guided Mode'}
              </span>
              <span>•</span>
              <span>{lesson.llm_provider}</span>
              <span>•</span>
              <span>Audio: {lesson.tts_engine ?? 'transcript only'}</span>
            </div>
          )}
        </div>

        <button
          type="button"
          onClick={() => generateMutation.mutate()}
          disabled={generateMutation.isPending || !hasFeature('lesson_generation')}
          title={
            hasFeature('lesson_generation')
              ? 'Generate or regenerate structured narrated lesson'
              : 'Start trial or activate a license key on /license to generate lessons'
          }
          className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-50"
        >
          <Volume2 className="h-3.5 w-3.5" />
          {generateMutation.isPending
            ? 'Generating Lesson & Audio...'
            : segments.length > 0
              ? 'Regenerate Lesson'
              : 'Generate Narrated Lesson'}
        </button>
      </div>

      {generateMutation.isError && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2.5 text-xs text-rose-300">
          Failed to generate lesson. Check backend logs and try again.
        </div>
      )}

      {(lesson?.tts_error || audioPlaybackError) && (
        <div className="flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-xs text-amber-200">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>
            {audioPlaybackError ||
              `TTS warning (written lesson retained): ${lesson?.tts_error}`}
          </span>
        </div>
      )}

      <audio
        ref={audioRef}
        onPlay={() => setIsSpeaking(true)}
        onPause={() => setIsSpeaking(false)}
        onError={() => {
          setIsSpeaking(false)
          setAudioPlaybackError('Narration audio file failed to load.')
        }}
        onEnded={() => {
          setIsSpeaking(false)
          if (!autoAdvance || !activeSegment) return
          const currentIdx = segments.findIndex((s) => s.id === activeSegment.id)
          const nextSeg = currentIdx >= 0 ? segments[currentIdx + 1] : undefined
          if (nextSeg && nextSeg.audio_url) {
            playSegmentAudio(nextSeg)
          }
        }}
        className="hidden"
      />

      {segments.length === 0 ? (
        <p className="rounded-lg border border-dashed border-slate-800 p-4 text-xs text-slate-400">
          Click <strong>Generate Narrated Lesson</strong> to synthesize a structured
          pre-video orientation, video-evidence status, 7-stage curriculum lesson, and
          offline spoken narration from verified medical knowledge.
        </p>
      ) : (
        <div className="space-y-3">
          {/* Active Segment & Subtitle Display */}
          {activeSegment && (
            <div className="space-y-2.5 rounded-lg border border-cyan-500/30 bg-slate-950/80 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="rounded bg-cyan-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                    {activeSegment.segment_type.replace(/_/g, ' ')}
                  </span>
                  <span
                    className={`rounded px-2 py-0.5 text-[10px] font-medium ${
                      activeSegment.is_video_timestamped
                        ? 'bg-emerald-500/15 text-emerald-300'
                        : 'bg-indigo-500/20 text-indigo-300'
                    }`}
                  >
                    {activeSegment.is_video_timestamped
                      ? `Video @ ${formatDuration(activeSegment.timestamp)}`
                      : 'Curriculum Guide (Not Video-Timestamped)'}
                  </span>
                </div>
                {activeSegment.recommended_pause && (
                  <span className="inline-flex items-center gap-1 rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-medium text-amber-300">
                    <PauseCircle className="h-3 w-3" />
                    Recommended Pause
                  </span>
                )}
              </div>

              <h3 className="text-xs font-semibold text-white">{activeSegment.title}</h3>
              <p className="text-xs leading-relaxed text-slate-200">
                {activeSegment.script_text}
              </p>

              {activeSegment.uncertainty_notice && (
                <p className="rounded-lg border border-slate-800 bg-slate-900/90 px-2.5 py-1.5 text-[11px] text-slate-300">
                  {activeSegment.uncertainty_notice}
                </p>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    disabled={!activeSegment.audio_url}
                    onClick={toggleAudio}
                    className="inline-flex items-center gap-1 rounded bg-emerald-500 px-2.5 py-1 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-40"
                  >
                    {isSpeaking ? (
                      <Pause className="h-3.5 w-3.5" />
                    ) : (
                      <Play className="h-3.5 w-3.5" />
                    )}
                    {isSpeaking ? 'Pause Audio' : 'Play Narration'}
                  </button>

                  <button
                    type="button"
                    disabled={!activeSegment.audio_url}
                    onClick={replayAudio}
                    title="Replay segment narration"
                    className="rounded border border-slate-700 p-1 text-slate-300 hover:bg-slate-800 disabled:opacity-40"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                  </button>
                </div>

                <div className="flex items-center gap-1">
                  {NARRATION_SPEEDS.map((spd) => (
                    <button
                      key={spd}
                      type="button"
                      onClick={() => setNarrationRate(spd)}
                      className={`rounded px-1.5 py-0.5 text-[11px] ${
                        narrationRate === spd
                          ? 'bg-cyan-500/20 text-cyan-300'
                          : 'text-slate-400 hover:text-white'
                      }`}
                    >
                      {spd}x
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Transcript Controls */}
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
            <span>Lesson Transcript ({segments.length} segments)</span>
            <div className="flex items-center gap-3">
              <label className="flex cursor-pointer items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={autoAdvance}
                  onChange={(e) => setAutoAdvance(e.target.checked)}
                  className="accent-cyan-400"
                />
                Continuous narration
              </label>
              <label className="flex cursor-pointer items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={syncWithVideo}
                  onChange={(e) => setSyncWithVideo(e.target.checked)}
                  className="accent-cyan-400"
                />
                Follow video
              </label>
            </div>
          </div>

          <div className="max-h-72 space-y-2.5 overflow-y-auto pr-1">
            {videoGroundedSegments.length > 0 && (
              <div className="space-y-1.5">
                <p className="flex items-center gap-1 text-[10px] font-semibold tracking-wide text-emerald-300 uppercase">
                  <Video className="h-3 w-3" />
                  Video-Grounded Segments
                </p>
                {videoGroundedSegments.map((seg) => {
                  const selected = activeSegment?.id === seg.id
                  return (
                    <button
                      key={seg.id}
                      type="button"
                      onClick={() => playSegmentAudio(seg)}
                      className={`w-full rounded-lg border p-2 text-left text-xs transition ${
                        selected
                          ? 'border-cyan-500/50 bg-cyan-500/10'
                          : 'border-slate-800 bg-slate-950/60 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-white">{seg.title}</span>
                        <span className="font-mono text-[10px] text-emerald-300">
                          {formatDuration(seg.timestamp)}
                        </span>
                      </div>
                      <p className="mt-1 line-clamp-2 text-[11px] text-slate-400">
                        {seg.script_text}
                      </p>
                    </button>
                  )
                })}
              </div>
            )}

            {curriculumSegments.length > 0 && (
              <div className="space-y-1.5">
                <p className="flex items-center gap-1 text-[10px] font-semibold tracking-wide text-indigo-300 uppercase">
                  <BookOpen className="h-3 w-3" />
                  Educational Curriculum Stages (Not Video Timestamps)
                </p>
                {curriculumSegments.map((seg) => {
                  const selected = activeSegment?.id === seg.id
                  return (
                    <button
                      key={seg.id}
                      type="button"
                      onClick={() => playSegmentAudio(seg)}
                      className={`w-full rounded-lg border p-2 text-left text-xs transition ${
                        selected
                          ? 'border-indigo-400/60 bg-indigo-500/10'
                          : 'border-slate-800 bg-slate-950/60 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-white">{seg.title}</span>
                        <span className="rounded bg-indigo-500/15 px-1.5 py-0.5 text-[9px] text-indigo-300">
                          Curriculum
                        </span>
                      </div>
                      <p className="mt-1 line-clamp-2 text-[11px] text-slate-400">
                        {seg.script_text}
                      </p>
                    </button>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
