import { type FormEvent, useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  AlertTriangle,
  Bookmark,
  BookmarkPlus,
  BookOpen,
  CheckCircle2,
  Eye,
  Film,
  MessageSquare,
  Pause,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Square,
  Volume2,
  VolumeX,
} from 'lucide-react'
import {
  askSimulationInstructor,
  createSimulationNarration,
  createSimulationNote,
  fetchSimulationCurriculum,
  formatDuration,
  resolveMediaUrl,
  updateSimulationNarrationTimestamps,
} from '../lib/api'
import type {
  CurriculumStageDetail,
  SimulationEvidenceSummary,
  SimulationNarrationSegment,
  SimulationQuestionResponse,
  SimulationSessionStatus,
} from '../types/simulation'

const NARRATION_SPEEDS = [0.75, 1, 1.25, 1.5]

interface SimulationInstructorPanelProps {
  sessionId: string | null
  sessionStatus: SimulationSessionStatus | null
  procedureType: string
  elapsedSeconds: number
  evidence: SimulationEvidenceSummary | null
  narrationSegments: SimulationNarrationSegment[]
}

export function SimulationInstructorPanel({
  sessionId,
  sessionStatus,
  procedureType,
  elapsedSeconds,
  evidence,
  narrationSegments,
}: SimulationInstructorPanelProps) {
  const queryClient = useQueryClient()
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const activePlayingSegRef = useRef<SimulationNarrationSegment | null>(null)
  const elapsedRef = useRef(elapsedSeconds)
  elapsedRef.current = elapsedSeconds

  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState<SimulationQuestionResponse | null>(null)
  const [pausedByQuestion, setPausedByQuestion] = useState(false)
  const [noteTitle, setNoteTitle] = useState('')
  const [noteText, setNoteText] = useState('')

  const [selectedStageIdx, setSelectedStageIdx] = useState(0)
  const [spokenEnabled, setSpokenEnabled] = useState(true)
  const [autoAdvanceCurriculum, setAutoAdvanceCurriculum] = useState(false)
  const [narrationSpeed, setNarrationSpeed] = useState(1)
  const [isAudioPlaying, setIsAudioPlaying] = useState(false)
  const [currentSeg, setCurrentSeg] = useState<SimulationNarrationSegment | null>(null)
  const [audioNotice, setAudioNotice] = useState<string | null>(null)

  const { data: stages = [] } = useQuery({
    queryKey: ['sim-curriculum', procedureType],
    queryFn: () => fetchSimulationCurriculum(procedureType),
  })

  const activeStage: CurriculumStageDetail | undefined = stages[selectedStageIdx]

  const finalizeSegmentEnd = async (seg: SimulationNarrationSegment | null) => {
    if (!seg || !sessionId) return
    const endTs = Number(Math.max(seg.start_timestamp + 0.1, elapsedRef.current).toFixed(2))
    try {
      await updateSimulationNarrationTimestamps(sessionId, seg.id, { end_timestamp: endTs })
      void queryClient.invalidateQueries({ queryKey: ['sim-detail', sessionId] })
    } catch {
      // Ignore background timestamp patch errors
    }
  }

  // Synchronize narration audio pause/stop when simulation session pauses or stops
  useEffect(() => {
    const el = audioRef.current
    if (!el) return
    if (sessionStatus === 'paused' && !el.paused) {
      el.pause()
      void finalizeSegmentEnd(activePlayingSegRef.current)
    } else if (sessionStatus === 'completed') {
      if (!el.paused) {
        el.pause()
        el.currentTime = 0
      }
      void finalizeSegmentEnd(activePlayingSegRef.current)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionStatus])

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.playbackRate = narrationSpeed
    }
  }, [narrationSpeed])

  useEffect(() => {
    const audioEl = audioRef.current
    return () => {
      if (audioEl && !audioEl.paused) {
        audioEl.pause()
      }
    }
  }, [])

  const triggerStageMutation = useMutation({
    mutationFn: async (stageIdx: number) => {
      if (!sessionId) throw new Error('Create a simulation session first.')
      const stage = stages[stageIdx]
      if (!stage) throw new Error('Select a curriculum stage.')
      return createSimulationNarration(sessionId, {
        curriculum_stage: stage.id,
        start_timestamp: Number(elapsedRef.current.toFixed(2)),
        synthesize_audio: spokenEnabled,
        teaching_mode: 'curriculum_guided',
      })
    },
    onSuccess: (seg) => {
      setAudioNotice(seg.tts_error ? `Audio fallback (captions retained): ${seg.tts_error}` : null)
      setCurrentSeg(seg)
      activePlayingSegRef.current = seg
      if (sessionId) {
        void queryClient.invalidateQueries({ queryKey: ['sim-detail', sessionId] })
      }
      if (spokenEnabled && seg.audio_url && audioRef.current) {
        const el = audioRef.current
        el.src = resolveMediaUrl(seg.audio_url)
        el.playbackRate = narrationSpeed
        void el.play().catch(() => {
          setAudioNotice('Browser paused audio autoplay; click Play/Resume Narration.')
        })
      }
    },
  })

  const askMutation = useMutation({
    mutationFn: (q: string) => {
      if (!sessionId) throw new Error('Create a simulation session first.')
      return askSimulationInstructor(sessionId, {
        question: q,
        timestamp: Number(elapsedRef.current.toFixed(2)),
        use_ollama: true,
      })
    },
    onSuccess: (res) => {
      setAnswer(res)
      if (sessionId) {
        void queryClient.invalidateQueries({ queryKey: ['sim-detail', sessionId] })
      }
    },
  })

  const noteMutation = useMutation({
    mutationFn: (kind: 'study_note' | 'bookmark') => {
      if (!sessionId) throw new Error('Create a simulation session first.')
      return createSimulationNote(sessionId, {
        timestamp: Number(elapsedRef.current.toFixed(2)),
        title: noteTitle.trim() || (kind === 'bookmark' ? 'Bookmarked Moment' : undefined),
        note: noteText.trim() || (kind === 'bookmark' ? 'Bookmarked key curriculum moment.' : ''),
        kind,
      })
    },
    onSuccess: () => {
      setNoteTitle('')
      setNoteText('')
      if (sessionId) {
        void queryClient.invalidateQueries({ queryKey: ['sim-detail', sessionId] })
      }
    },
  })

  const playSegment = (seg: SimulationNarrationSegment) => {
    setCurrentSeg(seg)
    activePlayingSegRef.current = seg
    setAudioNotice(null)
    if (!seg.audio_url || !audioRef.current) {
      setAudioNotice('Transcript only: no synthesized WAV audio on this segment.')
      return
    }
    const el = audioRef.current
    const url = resolveMediaUrl(seg.audio_url)
    if (el.src !== url) el.src = url
    el.playbackRate = narrationSpeed
    void el.play().catch((err: unknown) => {
      if (!(err instanceof DOMException && err.name === 'AbortError')) {
        setAudioNotice('Unable to play WAV audio in browser.')
      }
    })
  }

  const togglePauseResumeAudio = () => {
    const el = audioRef.current
    if (!el || !currentSeg?.audio_url) return
    if (el.paused) {
      el.playbackRate = narrationSpeed
      void el.play().catch((err: unknown) => {
        if (!(err instanceof DOMException && err.name === 'AbortError')) {
          setAudioNotice('Audio resume blocked by browser.')
        }
      })
    } else {
      el.pause()
    }
  }

  const replayAudio = () => {
    const el = audioRef.current
    if (!el || !currentSeg?.audio_url) return
    el.currentTime = 0
    el.playbackRate = narrationSpeed
    void el.play().catch((err: unknown) => {
      if (!(err instanceof DOMException && err.name === 'AbortError')) {
        setAudioNotice('Audio replay failed.')
      }
    })
  }

  const stopAudio = () => {
    const el = audioRef.current
    if (el) {
      el.pause()
      el.currentTime = 0
    }
    setIsAudioPlaying(false)
    void finalizeSegmentEnd(activePlayingSegRef.current)
  }

  const handleAsk = (e: FormEvent) => {
    e.preventDefault()
    if (!question.trim() || !sessionId) return
    // Pause live narration while asking instructor question (6.2 Section 7)
    if (audioRef.current && !audioRef.current.paused) {
      audioRef.current.pause()
      setPausedByQuestion(true)
    }
    askMutation.mutate(question.trim())
  }

  const handleResumeAfterQuestion = () => {
    setPausedByQuestion(false)
    if (audioRef.current && currentSeg?.audio_url) {
      audioRef.current.playbackRate = narrationSpeed
      void audioRef.current.play().catch(() => {})
    }
  }

  const handleAddNote = (e: FormEvent, kind: 'study_note' | 'bookmark' = 'study_note') => {
    e.preventDefault()
    if (!sessionId) return
    if (kind === 'study_note' && !noteText.trim()) return
    noteMutation.mutate(kind)
  }

  const sessionReady = Boolean(sessionId)

  return (
    <div className="space-y-4">
      <audio
        ref={audioRef}
        onPlay={() => setIsAudioPlaying(true)}
        onPause={() => setIsAudioPlaying(false)}
        onError={() => {
          setIsAudioPlaying(false)
          setAudioNotice('Narration audio playback failed; synchronized captions remain active.')
        }}
        onEnded={() => {
          setIsAudioPlaying(false)
          void finalizeSegmentEnd(activePlayingSegRef.current)
          if (
            autoAdvanceCurriculum &&
            sessionStatus === 'active' &&
            selectedStageIdx + 1 < stages.length
          ) {
            const nextIdx = selectedStageIdx + 1
            setSelectedStageIdx(nextIdx)
            triggerStageMutation.mutate(nextIdx)
          }
        }}
        className="hidden"
      />

      {/* Mode Badge & Live Evidence Status */}
      <div className="space-y-2.5 rounded-xl border border-slate-200 bg-white shadow-xs p-4 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Eye className="h-4 w-4 text-cyan-600" />
            Live Evidence Status
          </h2>
          <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
            LIVE SIMULATION MODE
          </span>
        </div>
        {!evidence ? (
          <p className="text-slate-500">
            Create and start a simulation session to track captured frames, ArUco coordinates, and evidence boundaries.
          </p>
        ) : (
          <div className="space-y-2 text-[11px]">
            <div>
              <p className="flex items-center gap-1 font-semibold text-slate-800">
                <Film className="h-3 w-3 text-slate-500" />
                Frame Captured
              </p>
              <p className="mt-0.5 text-slate-700">{evidence.frame_captured[0]}</p>
            </div>
            <div>
              <p className="flex items-center gap-1 font-semibold text-teal-700">
                <Eye className="h-3 w-3" />
                Frame Inspected
              </p>
              {evidence.frame_inspected.map((line, i) => (
                <p key={i} className="mt-0.5 text-slate-700">
                  {line}
                </p>
              ))}
            </div>
            <div>
              <p className="flex items-center gap-1 font-semibold text-cyan-700">
                <Sparkles className="h-3 w-3" />
                AI Prediction
              </p>
              <p className="mt-0.5 text-amber-800">{evidence.ai_predictions[0]}</p>
            </div>
            <div>
              <p className="flex items-center gap-1 font-semibold text-emerald-700">
                <CheckCircle2 className="h-3 w-3" />
                Educator Verified
              </p>
              <p className="mt-0.5 text-slate-700">{evidence.educator_verified[0]}</p>
            </div>
          </div>
        )}
      </div>

      {/* Synchronized Curriculum-Guided Instructor */}
      <div className="space-y-3 rounded-xl border border-slate-200 bg-white shadow-xs p-4 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <BookOpen className="h-4 w-4 text-indigo-400" />
            Synchronized Live Instructor
          </h2>
          <span className="rounded bg-indigo-500/20 px-2 py-0.5 text-[10px] font-semibold text-indigo-700">
            Curriculum-Guided (Not Camera Vision)
          </span>
        </div>

        {/* Spoken & Auto-Curriculum Toggles */}
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2 text-[11px]">
          <label className="flex cursor-pointer items-center gap-1.5 text-slate-800">
            <input
              type="checkbox"
              checked={spokenEnabled}
              onChange={(e) => {
                const next = e.target.checked
                setSpokenEnabled(next)
                if (!next && audioRef.current && !audioRef.current.paused) {
                  stopAudio()
                }
              }}
              className="accent-emerald-400"
            />
            {spokenEnabled ? (
              <Volume2 className="h-3.5 w-3.5 text-emerald-600" />
            ) : (
              <VolumeX className="h-3.5 w-3.5 text-slate-500" />
            )}
            Spoken Narration {spokenEnabled ? 'Enabled' : 'Muted (Text Only)'}
          </label>

          <label className="flex cursor-pointer items-center gap-1.5 text-slate-700">
            <input
              type="checkbox"
              checked={autoAdvanceCurriculum}
              onChange={(e) => setAutoAdvanceCurriculum(e.target.checked)}
              className="accent-indigo-400"
            />
            Auto Curriculum Advance
          </label>
        </div>

        {stages.length > 0 && activeStage && (
          <div className="space-y-2.5 rounded-lg border border-slate-200 bg-slate-50/70 p-3">
            <div className="flex flex-wrap gap-1">
              {stages.map((st, idx) => (
                <button
                  key={st.id}
                  type="button"
                  onClick={() => setSelectedStageIdx(idx)}
                  className={`rounded px-2 py-1 text-[10px] font-medium transition ${
                    idx === selectedStageIdx
                      ? 'bg-indigo-500 text-slate-900'
                      : 'bg-white shadow-xs text-slate-500 hover:text-slate-900'
                  }`}
                >
                  {idx + 1}. {st.display_name}
                </button>
              ))}
            </div>

            <div className="space-y-1.5 text-[11px]">
              <p className="text-xs font-semibold text-slate-900">
                Stage {activeStage.stage_index}: {activeStage.display_name}
              </p>
              <p className="text-slate-800">
                <strong className="text-slate-700">Covers:</strong> {activeStage.what_it_covers}
              </p>
              <p className="text-slate-700">
                <strong className="text-slate-800">Why it matters:</strong> {activeStage.why_it_matters}
              </p>
              <p className="text-slate-700">
                <strong className="text-cyan-700">Anatomy:</strong>{' '}
                {activeStage.relevant_anatomy.join(', ')}
              </p>
              <p className="text-slate-700">
                <strong className="text-emerald-700">Instruments:</strong>{' '}
                {activeStage.relevant_instruments.join(', ')}
              </p>
              <p className="text-slate-500">
                <strong className="text-slate-700">Terminology:</strong>{' '}
                {activeStage.key_terminology.join(' • ')}
              </p>
              {activeStage.learning_questions.length > 0 && (
                <p className="text-indigo-200/90">
                  <strong>Study Prompt:</strong> {activeStage.learning_questions[0]}
                </p>
              )}
              <p className="rounded border border-amber-500/25 bg-amber-500/10 px-2 py-1 text-[10px] text-amber-800">
                {activeStage.non_visual_notice}
              </p>
            </div>

            {/* Narration Playback & Clock Recording Controls */}
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  disabled={!sessionReady || triggerStageMutation.isPending}
                  onClick={() => triggerStageMutation.mutate(selectedStageIdx)}
                  className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700 disabled:opacity-40"
                >
                  <Play className="h-3.5 w-3.5" />
                  {triggerStageMutation.isPending
                    ? 'Preparing...'
                    : spokenEnabled
                      ? `Narrate & Log @ ${formatDuration(elapsedSeconds)}`
                      : `Log Explanation @ ${formatDuration(elapsedSeconds)}`}
                </button>

                {currentSeg?.audio_url && (
                  <>
                    <button
                      type="button"
                      onClick={togglePauseResumeAudio}
                      className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-[11px] text-slate-800 hover:bg-slate-100"
                    >
                      {isAudioPlaying ? (
                        <Pause className="h-3 w-3" />
                      ) : (
                        <Play className="h-3 w-3" />
                      )}
                      {isAudioPlaying ? 'Pause' : 'Resume'}
                    </button>
                    <button
                      type="button"
                      onClick={replayAudio}
                      title="Replay current explanation"
                      className="rounded border border-slate-300 p-1 text-slate-700 hover:bg-slate-100"
                    >
                      <RotateCcw className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      onClick={stopAudio}
                      title="Stop narration"
                      className="rounded border border-slate-300 p-1 text-slate-700 hover:bg-slate-100"
                    >
                      <Square className="h-3 w-3" />
                    </button>
                  </>
                )}
              </div>

              <div className="flex items-center gap-1">
                {NARRATION_SPEEDS.map((spd) => (
                  <button
                    key={spd}
                    type="button"
                    onClick={() => setNarrationSpeed(spd)}
                    className={`rounded px-1.5 py-0.5 text-[10px] ${
                      narrationSpeed === spd
                        ? 'bg-cyan-500/20 text-cyan-700'
                        : 'text-slate-500 hover:text-slate-900'
                    }`}
                  >
                    {spd}x
                  </button>
                ))}
              </div>
            </div>

            {!sessionReady && (
              <p className="text-[10px] text-amber-700">
                Create and start a simulation session to record synchronized instructor narration timestamps.
              </p>
            )}
          </div>
        )}

        {/* Synchronized Captions & Audio Feedback */}
        {currentSeg && (
          <div className="space-y-1 rounded-lg border border-cyan-500/30 bg-slate-50 p-2.5 text-[11px]">
            <div className="flex items-center justify-between gap-2 text-[10px] text-cyan-700">
              <span className="font-semibold uppercase">
                Live Caption ({currentSeg.title})
              </span>
              <span className="font-mono">
                {formatDuration(currentSeg.start_timestamp)} →{' '}
                {currentSeg.end_timestamp != null
                  ? formatDuration(currentSeg.end_timestamp)
                  : '--:--'}
              </span>
            </div>
            <p className="leading-relaxed text-slate-800">{currentSeg.script_text}</p>
          </div>
        )}

        {audioNotice && (
          <p className="flex items-start gap-1.5 rounded border border-amber-500/30 bg-amber-500/10 px-2.5 py-1.5 text-[11px] text-amber-800">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>{audioNotice}</span>
          </p>
        )}

        {/* Recorded Synchronized Segments */}
        {narrationSegments.length > 0 && (
          <div className="space-y-1.5 border-t border-slate-200 pt-2">
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
              Recorded Session Narration ({narrationSegments.length})
            </p>
            <div className="max-h-36 space-y-1 overflow-y-auto pr-1">
              {narrationSegments.map((seg) => (
                <button
                  key={seg.id}
                  type="button"
                  onClick={() => playSegment(seg)}
                  className={`flex w-full items-center justify-between gap-2 rounded border px-2 py-1.5 text-left text-[11px] transition ${
                    currentSeg?.id === seg.id
                      ? 'border-cyan-500/50 bg-cyan-500/10 text-white'
                      : 'border-slate-200 bg-slate-50/60 text-slate-700 hover:border-slate-300'
                  }`}
                >
                  <span className="truncate font-medium">{seg.title}</span>
                  <span className="shrink-0 font-mono text-[10px] text-emerald-700">
                    {formatDuration(seg.start_timestamp)}–
                    {seg.end_timestamp != null ? formatDuration(seg.end_timestamp) : '...'}
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Session-gated Study Notes & Bookmarks */}
      <form
        onSubmit={(e) => handleAddNote(e, 'study_note')}
        className="space-y-2 rounded-xl border border-slate-200 bg-white shadow-xs p-4 text-xs"
      >
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 font-semibold text-slate-900">
            <BookmarkPlus className="h-4 w-4 text-amber-400" />
            Timestamped Note &amp; Bookmark
          </span>
          <span className="font-mono text-[11px] text-cyan-700">
            @ {formatDuration(elapsedSeconds)}
          </span>
        </div>
        {!sessionReady ? (
          <p className="rounded border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] text-slate-500">
            Notes and bookmarks unlock after you create a simulation session.
          </p>
        ) : (
          <>
            <input
              type="text"
              value={noteTitle}
              onChange={(e) => setNoteTitle(e.target.value)}
              placeholder="Label (optional)"
              className="w-full rounded border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-slate-900 placeholder:text-slate-500"
            />
            <div className="flex flex-wrap gap-2">
              <input
                type="text"
                value={noteText}
                onChange={(e) => setNoteText(e.target.value)}
                placeholder="Record simulation observation or study note..."
                className="min-w-0 flex-1 rounded border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-slate-900 placeholder:text-slate-500"
              />
              <button
                type="submit"
                disabled={!noteText.trim() || noteMutation.isPending}
                className="rounded bg-amber-400 px-3 py-1.5 font-semibold text-slate-900 hover:bg-amber-300 disabled:opacity-50"
              >
                Save Note
              </button>
              <button
                type="button"
                onClick={(e) => handleAddNote(e, 'bookmark')}
                disabled={noteMutation.isPending}
                title="Bookmark current timestamp"
                className="inline-flex items-center gap-1 rounded border border-amber-500/40 px-2.5 py-1.5 font-semibold text-amber-700 hover:bg-amber-500/10 disabled:opacity-50"
              >
                <Bookmark className="h-3.5 w-3.5" />
                Bookmark
              </button>
            </div>
          </>
        )}
      </form>

      {/* Session-gated Live Q&A */}
      <div className="space-y-3 rounded-xl border border-slate-200 bg-white shadow-xs p-4 text-xs">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <MessageSquare className="h-4 w-4 text-cyan-600" />
          Ask Simulation Instructor
        </h2>
        {!sessionReady ? (
          <p className="rounded border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] text-slate-500">
            Session-aware questions require an active or saved simulation session.
          </p>
        ) : (
          <form onSubmit={handleAsk} className="flex gap-2">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about anatomy, instruments, or CVS..."
              className="flex-1 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-slate-900 placeholder:text-slate-500"
            />
            <button
              type="submit"
              disabled={!question.trim() || askMutation.isPending}
              className="inline-flex items-center gap-1 rounded-lg bg-cyan-600 px-3 py-1.5 font-semibold text-white hover:bg-cyan-700 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Ask
            </button>
          </form>
        )}

        {pausedByQuestion && (
          <button
            type="button"
            onClick={handleResumeAfterQuestion}
            className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-500/30"
          >
            <Play className="h-3 w-3" />
            Resume Paused Narration
          </button>
        )}

        {answer && (
          <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50/80 p-3 text-[11px]">
            <p className="text-slate-900">{answer.answer_summary}</p>
            {answer.references.length > 0 && (
              <p className="text-[10px] text-cyan-700">
                Sources: {answer.references.map((r) => r.source_title).join(' • ')}
              </p>
            )}
            <div className="border-t border-slate-200 pt-2 text-amber-800">
              <p className="flex items-center gap-1 font-semibold text-amber-700">
                <AlertTriangle className="h-3 w-3" />
                Uncertain or Unverified
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4">
                {answer.uncertain_or_unverified.map((u, idx) => (
                  <li key={idx}>{u}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
