import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft,
  BookOpen,
  ClipboardCheck,
  Clock,
  Cpu,
  Film,
  Layers,
  MessageSquare,
  Volume2,
} from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { StudentQAPanel } from '../ai-tutor/StudentQAPanel'
import { AnnotationStudioPanel } from '../annotation-engine/AnnotationStudioPanel'
import { SelfCheckQuizPanel } from '../assessments/SelfCheckQuizPanel'
import {
  fetchAnnotations,
  fetchEvents,
  fetchFrames,
  fetchLesson,
  fetchVideo,
  fetchVideos,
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

type WorkspaceTab = 'instructor' | 'qa' | 'overlays' | 'quiz' | 'replay'

export function LessonWorkspacePage() {
  const { videoId: routeVideoId } = useParams<{ videoId: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { currentTime, duration } = useLessonStore()

  const [intervalSeconds, setIntervalSeconds] = useState(2)
  const [processError, setProcessError] = useState<string | null>(null)
  const [showOverlays, setShowOverlays] = useState(true)
  const [allowDimming, setAllowDimming] = useState(true)
  const [showZoomPanel, setShowZoomPanel] = useState(true)
  const [authoringMode, setAuthoringMode] = useState(false)
  const [activeTab, setActiveTab] = useState<WorkspaceTab>('instructor')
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

  const { data: allVideos } = useQuery({
    queryKey: ['videos'],
    queryFn: fetchVideos,
  })

  const effectiveVideoId = routeVideoId ?? allVideos?.items[0]?.id

  const {
    data: video,
    isLoading,
    isError,
  } = useQuery({
    queryKey: ['video', effectiveVideoId],
    queryFn: () => fetchVideo(effectiveVideoId!),
    enabled: Boolean(effectiveVideoId),
  })

  const { data: framesData } = useQuery({
    queryKey: ['frames', effectiveVideoId],
    queryFn: () => fetchFrames(effectiveVideoId!),
    enabled: Boolean(effectiveVideoId),
  })

  const { data: eventsData } = useQuery({
    queryKey: ['events', effectiveVideoId],
    queryFn: () => fetchEvents(effectiveVideoId!),
    enabled: Boolean(effectiveVideoId),
  })

  const { data: lessonData } = useQuery({
    queryKey: ['lesson', effectiveVideoId],
    queryFn: () => fetchLesson(effectiveVideoId!),
    enabled: Boolean(effectiveVideoId),
  })

  const { data: annotationsData } = useQuery({
    queryKey: ['annotations', effectiveVideoId],
    queryFn: () => fetchAnnotations(effectiveVideoId!),
    enabled: Boolean(effectiveVideoId),
  })

  const { data: simSync } = useQuery({
    queryKey: ['sim-sync', effectiveVideoId],
    queryFn: () => fetchVideoSimulationSync(effectiveVideoId!),
    enabled: Boolean(effectiveVideoId),
  })

  const metadataMutation = useMutation({
    mutationFn: (meta: { duration_seconds: number; width: number; height: number }) =>
      updateVideoMetadata(effectiveVideoId!, meta),
    onSuccess: (updated) => {
      queryClient.setQueryData(['video', effectiveVideoId], updated)
      void queryClient.invalidateQueries({ queryKey: ['videos'] })
    },
  })

  const processMutation = useMutation({
    mutationFn: () =>
      processVideo(effectiveVideoId!, {
        interval_seconds: intervalSeconds,
        max_frames: 60,
      }),
    onSuccess: () => {
      setProcessError(null)
      void queryClient.invalidateQueries({ queryKey: ['video', effectiveVideoId] })
      void queryClient.invalidateQueries({ queryKey: ['videos'] })
      void queryClient.invalidateQueries({ queryKey: ['frames', effectiveVideoId] })
      void queryClient.invalidateQueries({ queryKey: ['events', effectiveVideoId] })
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'FFmpeg video processing failed.'
      setProcessError(msg)
    },
  })

  if (!effectiveVideoId && allVideos && allVideos.items.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-200 bg-white shadow-xs p-10 text-center">
        <Film className="mx-auto h-9 w-9 text-slate-500" />
        <h2 className="mt-3 text-base font-semibold text-slate-900">No Video Selected</h2>
        <p className="mt-1 text-xs text-slate-500">
          Upload an educational surgical video or record a live simulation session to launch the AI
          Learning Workspace.
        </p>
        <Link
          to="/library"
          className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-700"
        >
          Open Video Library
        </Link>
      </div>
    )
  }

  if (isLoading || !effectiveVideoId) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white shadow-xs p-8 text-center text-sm text-slate-500">
        Loading AI Learning Workspace...
      </div>
    )
  }

  if (isError || !video) {
    return (
      <div className="space-y-4 rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6">
        <p className="text-sm text-rose-700">Unable to load this surgical lesson.</p>
        <Link
          to="/library"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-cyan-700 hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Video Library
        </Link>
      </div>
    )
  }

  const tabs: Array<{ id: WorkspaceTab; label: string; icon: typeof Volume2 }> = [
    ...(simSync?.is_live_simulation_recording
      ? [{ id: 'replay' as const, label: 'Synced Replay', icon: Film }]
      : []),
    { id: 'instructor', label: 'AI Instructor', icon: Volume2 },
    { id: 'qa', label: 'Ask AI', icon: MessageSquare },
    { id: 'overlays', label: 'Overlays', icon: Layers },
    { id: 'quiz', label: 'Self-Check', icon: ClipboardCheck },
  ]

  const selectedTab =
    activeTab === 'replay' && !simSync?.is_live_simulation_recording
      ? 'instructor'
      : activeTab

  return (
    <div className="space-y-5">
      {/* Workspace Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white shadow-xs p-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <Link
              to="/library"
              className="inline-flex items-center gap-1 font-medium text-cyan-600 hover:text-cyan-700"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Video Library
            </Link>
            {allVideos && allVideos.items.length > 1 && (
              <select
                aria-label="Switch active lesson video"
                value={effectiveVideoId}
                onChange={(e) => navigate(`/lessons/${e.target.value}`)}
                className="max-w-xs rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-[11px] text-slate-800 focus:border-cyan-500 focus:outline-none"
              >
                {allVideos.items.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.title}
                  </option>
                ))}
              </select>
            )}
          </div>

          <div className="mt-1.5 flex flex-wrap items-center gap-2">
            <h2 className="truncate text-lg font-bold text-slate-900">{video.title}</h2>
            {simSync?.is_live_simulation_recording && (
              <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-emerald-700">
                Post-Session Learning Mode
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500">
            {video.procedure_type.replace(/_/g, ' ')} • {video.original_filename} •{' '}
            {formatFileSize(video.file_size_bytes)}
            {video.width && video.height ? ` • ${video.width}×${video.height}` : ''}
            {video.fps ? ` • ${video.fps} FPS` : ''}
            {video.codec ? ` • ${video.codec}` : ''}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-700">
            <span>Sample</span>
            <select
              aria-label="Frame sampling interval"
              value={intervalSeconds}
              onChange={(e) => setIntervalSeconds(Number(e.target.value))}
              className="rounded bg-white shadow-xs px-1.5 py-0.5 text-xs text-slate-900 focus:outline-none"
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
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-50"
          >
            <Cpu className="h-3.5 w-3.5" />
            {processMutation.isPending
              ? 'Processing...'
              : video.status === 'processed'
                ? 'Re-index Frames'
                : 'Extract Frames'}
          </button>

          <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-700">
            <Clock className="h-3.5 w-3.5 text-cyan-600" />
            <span className="font-mono">{formatDuration(currentTime)}</span>
          </div>
        </div>
      </div>

      {processError && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-800">
          {processError}
        </div>
      )}

      {/* Primary Video-First Workspace */}
      <div className="grid gap-6 xl:grid-cols-12">
        <div className="space-y-4 xl:col-span-8">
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

          <SurgicalTimeline
            videoId={video.id}
            durationSeconds={duration || video.duration_seconds || 0}
            frames={framesData?.items ?? []}
            events={eventsData?.items ?? []}
          />

          <PhaseAnalysisPanel
            videoId={video.id}
            durationSeconds={duration || video.duration_seconds || 0}
            events={eventsData?.items ?? []}
          />
        </div>

        {/* Organized Tabbed Instructor & Evidence Rail */}
        <aside className="space-y-4 xl:col-span-4">
          <div
            role="tablist"
            aria-label="Workspace tools"
            className="flex flex-wrap gap-1 rounded-xl border border-slate-200 bg-white shadow-xs p-1.5"
          >
            {tabs.map((tab) => {
              const Icon = tab.icon
              const active = selectedTab === tab.id
              return (
                <button
                  key={tab.id}
                  role="tab"
                  aria-selected={active}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11px] font-medium transition ${
                    active
                      ? 'bg-cyan-600 text-white hover:bg-cyan-700 shadow-xs'
                      : 'text-slate-700 hover:bg-white shadow-xs hover:text-slate-900'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {tab.label}
                </button>
              )
            })}
          </div>

          {selectedTab === 'replay' && simSync?.is_live_simulation_recording && (
            <SyncedSimulationTrackPanel
              syncData={simSync}
              onActiveCaptionChange={setActiveCaption}
            />
          )}

          {selectedTab === 'instructor' && (
            <div className="space-y-4">
              {simSync?.is_live_simulation_recording && (
                <SyncedSimulationTrackPanel
                  syncData={simSync}
                  onActiveCaptionChange={setActiveCaption}
                />
              )}
              <NarrationPlayerPanel videoId={video.id} lesson={lessonData} />
            </div>
          )}

          {selectedTab === 'qa' && <StudentQAPanel videoId={video.id} />}

          {selectedTab === 'overlays' && (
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
          )}

          {selectedTab === 'quiz' && (
            <SelfCheckQuizPanel
              videoId={video.id}
              questions={lessonData?.questions ?? []}
              references={lessonData?.references ?? []}
            />
          )}

          {video.description && (
            <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
              <h3 className="flex items-center gap-2 text-xs font-semibold text-slate-900">
                <BookOpen className="h-3.5 w-3.5 text-cyan-600" />
                Lesson Overview Notes
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
                {video.description}
              </p>
            </div>
          )}
        </aside>
      </div>
    </div>
  )
}
