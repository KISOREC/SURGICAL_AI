import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft,
  BookOpen,
  Clock,
  Layers,
  MessageSquare,
  Sparkles,
  Volume2,
} from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import {
  fetchVideo,
  formatDuration,
  formatFileSize,
  updateVideoMetadata,
} from '../lib/api'
import { useLessonStore } from '../stores/useLessonStore'
import { SurgicalVideoPlayer } from '../video-player/SurgicalVideoPlayer'

export function LessonWorkspacePage() {
  const { videoId } = useParams<{ videoId: string }>()
  const queryClient = useQueryClient()
  const { currentTime } = useLessonStore()

  const {
    data: video,
    isLoading,
    isError,
  } = useQuery({
    queryKey: ['video', videoId],
    queryFn: () => fetchVideo(videoId!),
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
          <h1 className="mt-1 text-xl font-bold text-white">{video.title}</h1>
          <p className="text-xs text-slate-400">
            {video.procedure_type.replace(/_/g, ' ')} • {video.original_filename} •{' '}
            {formatFileSize(video.file_size_bytes)}
            {video.width && video.height ? ` • ${video.width}×${video.height}` : ''}
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-slate-300">
          <Clock className="h-3.5 w-3.5 text-cyan-400" />
          Timestamp: <span className="font-mono">{formatDuration(currentTime)}</span>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <SurgicalVideoPlayer
            video={video}
            onMetadataDetected={(meta) => metadataMutation.mutate(meta)}
          />

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <Layers className="h-4 w-4 text-cyan-400" />
                Surgical Phase &amp; Event Timeline
              </h2>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-400">
                Milestones 2–3 Pending
              </span>
            </div>
            <p className="mt-2 text-xs text-slate-400">
              Frame extraction, timestamped event storage, and validated surgical phase
              predictions will appear here once FFmpeg processing (Milestone 2) and a
              verified phase model adapter (Milestone 3) are enabled. No synthetic
              predictions are generated.
            </p>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <Sparkles className="h-4 w-4 text-cyan-400" />
              AI Surgical Instructor
            </h2>
            <p className="mt-2 text-xs text-slate-400">
              Evidence-grounded pre-lesson introductions, phase explanations, and cited
              medical reasoning will appear here in Milestone 4 after knowledge-base
              ingestion is configured.
            </p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <Volume2 className="h-4 w-4 text-cyan-400" />
              Synchronized Narration
            </h2>
            <p className="mt-2 text-xs text-slate-400">
              Offline TTS narration and synchronized transcripts are scheduled for
              Milestone 4.
            </p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <MessageSquare className="h-4 w-4 text-cyan-400" />
              Student Q&amp;A &amp; References
            </h2>
            <p className="mt-2 text-xs text-slate-400">
              Ask timestamp-anchored medical questions once RAG (`pgvector`) is enabled in
              Milestone 4.
            </p>
          </div>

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
