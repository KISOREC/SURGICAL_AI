import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, BookOpen, Clock, Cpu } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { StudentQAPanel } from '../ai-tutor/StudentQAPanel'
import { AnnotationStudioPanel } from '../annotation-engine/AnnotationStudioPanel'
import { SelfCheckQuizPanel } from '../assessments/SelfCheckQuizPanel'
import {
  fetchAnnotations,
  fetchEvents,
  fetchFrames,
  fetchLesson,
  fetchVideo,
  fetchVideoSimulationSync,
  formatDuration,
  formatFileSize,
  processVideo,
  updateVideoMetadata,
} from '../lib/api'
import { NarrationPlayerPanel } from '../narration/NarrationPlayerPanel'
import { SyncedSimulationTrackPanel } from '../simulation/SyncedSimulationTrackPanel'
import { useLessonStore } from '../stores/useLessonStore'
import { PhaseAnalysisPanel } from '../timeline/PhaseAnalysisPanel'
import { SurgicalTimeline } from '../timeline/SurgicalTimeline'
import { SurgicalVideoPlayer } from '../video-player/SurgicalVideoPlayer'

export function LessonWorkspacePage() {
  const { videoId } = useParams<{ videoId: string }>()
  const queryClient = useQueryClient()
  const { currentTime, duration } = useLessonStore()
  const [intervalSeconds, setIntervalSeconds] = useState(2)
  const [processError, setProcessError] = useState<string | null>(null)
  const [showOverlays, setShowOverlays] = useState(true)
  const [allowDimming, setAllowDimming] = useState(true)
  const [showZoomPanel, setShowZoomPanel] = useState(true)
  const [authoringMode, setAuthoringMode] = useState(false)
  const [activeCaption, setActiveCaption] = useState<{
    title: string
    text: string
  } | null>(null)
  const [pickedRegion, setPickedRegion] = useState<{
    x: number
    y: number
    width?: number
    height?: number
  } | null>(null)

  const {
    data: video,
    isLoading,
    isError,
  } = useQuery({
    queryKey: ['video', videoId],
    queryFn: () => fetchVideo(videoId!),
    enabled: Boolean(videoId),
  })

  const { data: framesData } = useQuery({
    queryKey: ['frames', videoId],
    queryFn: () => fetchFrames(videoId!),
    enabled: Boolean(videoId),
  })

  const { data: eventsData } = useQuery({
    queryKey: ['events', videoId],
    queryFn: () => fetchEvents(videoId!),
    enabled: Boolean(videoId),
  })

  const { data: lessonData } = useQuery({
    queryKey: ['lesson', videoId],
    queryFn: () => fetchLesson(videoId!),
    enabled: Boolean(videoId),
  })

  const { data: annotationsData } = useQuery({
    queryKey: ['annotations', videoId],
    queryFn: () => fetchAnnotations(videoId!),
    enabled: Boolean(videoId),
  })

  const { data: simSync } = useQuery({
    queryKey: ['sim-sync', videoId],
    queryFn: () => fetchVideoSimulationSync(videoId!),
    enabled: Boolean(videoId),
  })

  const metadataMutation = useMutation({
    mutationFn: (meta: { duration_seconds: number; width: number; height: number }) =>
      updateVideoMetadata(videoId!, meta),
    onSuccess: (updated) => {
      queryClient.setQueryData(['video', videoId], updated)
      void queryClient.invalidateQueries({ queryKey: ['videos'] })
    },
  })

  const processMutation = useMutation({
    mutationFn: () =>
      processVideo(videoId!, {
        interval_seconds: intervalSeconds,
        max_frames: 60,
      }),
    onSuccess: () => {
      setProcessError(null)
      void queryClient.invalidateQueries({ queryKey: ['video', videoId] })
      void queryClient.invalidateQueries({ queryKey: ['videos'] })
      void queryClient.invalidateQueries({ queryKey: ['frames', videoId] })
      void queryClient.invalidateQueries({ queryKey: ['events', videoId] })
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'FFmpeg video processing failed.'
      setProcessError(msg)
    },
  })

  if (isLoading) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-8 text-center text-sm text-slate-400">
        Loading surgical learning workspace...
      </div>
    )
  }

  if (isError || !video) {
    return (
      <div className="space-y-4 rounded-xl border border-rose-500/30 bg-rose-500/10 p-6">
        <p className="text-sm text-rose-300">Unable to load this surgical lesson.</p>
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-cyan-300 hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Lesson Library
        </Link>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-cyan-400 hover:text-cyan-300"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Lesson Library
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="mt-1 text-xl font-bold text-white">{video.title}</h1>
            {simSync?.is_live_simulation_recording && (
              <span className="mt-1 rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-emerald-300">
                POST-SESSION LEARNING MODE
              </span>
            )}
          </div>
          <p className="text-xs text-slate-400">
            {video.procedure_type.replace(/_/g, ' ')} • {video.original_filename} •{' '}
            {formatFileSize(video.file_size_bytes)}
            {video.width && video.height ? ` • ${video.width}×${video.height}` : ''}
            {video.fps ? ` • ${video.fps} FPS` : ''}
            {video.codec ? ` • ${video.codec}` : ''}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-300">
            <span>Sample every</span>
            <select
              value={intervalSeconds}
              onChange={(e) => setIntervalSeconds(Number(e.target.value))}
              className="rounded bg-slate-950 px-1.5 py-0.5 text-xs text-white focus:outline-none"
            >
              <option value={1}>1s</option>
              <option value={2}>2s</option>
              <option value={5}>5s</option>
              <option value={10}>10s</option>
            </select>
          </div>

          <button
            type="button"
            onClick={() => processMutation.mutate()}
            disabled={processMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
          >
            <Cpu className="h-3.5 w-3.5" />
            {processMutation.isPending
              ? 'Processing FFmpeg...'
              : video.status === 'processed'
                ? 'Re-extract Frames'
                : 'Process Video (FFmpeg)'}
          </button>

          <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-slate-300">
            <Clock className="h-3.5 w-3.5 text-cyan-400" />
            <span className="font-mono">{formatDuration(currentTime)}</span>
          </div>
        </div>
      </div>

      {processError && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-300">
          {processError}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <SurgicalVideoPlayer
            video={video}
            annotations={annotationsData?.items ?? []}
            activeCaption={activeCaption}
            showOverlays={showOverlays}
            allowDimming={allowDimming}
            showZoomPanel={showZoomPanel}
            authoringMode={authoringMode}
            onPickRegion={setPickedRegion}
            onMetadataDetected={(meta) => metadataMutation.mutate(meta)}
          />

          <AnnotationStudioPanel
            videoId={video.id}
            annotations={annotationsData?.items ?? []}
            showOverlays={showOverlays}
            onToggleOverlays={() => setShowOverlays((prev) => !prev)}
            allowDimming={allowDimming}
            onToggleDimming={() => setAllowDimming((prev) => !prev)}
            showZoomPanel={showZoomPanel}
            onToggleZoomPanel={() => setShowZoomPanel((prev) => !prev)}
            authoringMode={authoringMode}
            onToggleAuthoringMode={() => setAuthoringMode((prev) => !prev)}
            pickedRegion={pickedRegion}
          />

          <PhaseAnalysisPanel
            videoId={video.id}
            durationSeconds={duration || video.duration_seconds || 0}
            events={eventsData?.items ?? []}
          />

          <SurgicalTimeline
            videoId={video.id}
            durationSeconds={duration || video.duration_seconds || 0}
            frames={framesData?.items ?? []}
            events={eventsData?.items ?? []}
          />
        </div>

        <aside className="space-y-4">
          {simSync?.is_live_simulation_recording && (
            <SyncedSimulationTrackPanel
              syncData={simSync}
              onActiveCaptionChange={setActiveCaption}
            />
          )}
          <NarrationPlayerPanel videoId={video.id} lesson={lessonData} />
          <StudentQAPanel videoId={video.id} />
          <SelfCheckQuizPanel
            videoId={video.id}
            questions={lessonData?.questions ?? []}
            references={lessonData?.references ?? []}
          />

          {video.description && (
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <BookOpen className="h-4 w-4 text-cyan-400" />
                Lesson Notes
              </h2>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">
                {video.description}
              </p>
            </div>
          )}
        </aside>
      </div>
    </div>
  )
}
