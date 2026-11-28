import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Calendar, Film, PlayCircle, Trash2 } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { VideoUploadCard } from '../components/VideoUploadCard'
import { FeatureGateNotice } from '../licensing/LicensingContext'
import {
  deleteVideo,
  fetchVideos,
  formatDuration,
  formatFileSize,
  resolveMediaUrl,
} from '../lib/api'

export function LibraryPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [failedThumbs, setFailedThumbs] = useState<Record<string, boolean>>({})

  const { data, isLoading, isError } = useQuery({
    queryKey: ['videos'],
    queryFn: fetchVideos,
  })

  const deleteMutation = useMutation({
    mutationFn: deleteVideo,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['videos'] })
    },
  })

  return (
    <div className="space-y-8">
      <section>
        <h1 className="text-2xl font-bold text-white">Surgical Lesson Library</h1>
        <p className="mt-1 text-sm text-slate-400">
          Upload recorded surgical procedures or laparoscopic simulation sessions to begin
          structured study.
        </p>
      </section>

      <FeatureGateNotice
        featureKey="video_upload"
        title="Video Upload & Frame Processing"
      >
        <VideoUploadCard onUploaded={(videoId) => navigate(`/lessons/${videoId}`)} />
      </FeatureGateNotice>

      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-white">Saved Lessons</h2>
          <span className="text-xs text-slate-400">
            {data ? `${data.total} lesson${data.total === 1 ? '' : 's'}` : ''}
          </span>
        </div>

        {isLoading && (
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-8 text-center text-sm text-slate-400">
            Loading uploaded surgical lessons...
          </div>
        )}

        {isError && (
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 text-sm text-rose-300">
            Could not connect to the Surgical AI backend API. Verify FastAPI is running on
            port 8000.
          </div>
        )}

        {data && data.items.length === 0 && (
          <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/50 p-10 text-center">
            <Film className="mx-auto h-8 w-8 text-slate-500" />
            <p className="mt-3 text-sm font-medium text-slate-300">No videos uploaded yet</p>
            <p className="mt-1 text-xs text-slate-500">
              Upload an MP4 or MOV recording above to open the interactive lesson player.
            </p>
          </div>
        )}

        {data && data.items.length > 0 && (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {data.items.map((video) => (
              <div
                key={video.id}
                className="flex flex-col justify-between overflow-hidden rounded-xl border border-slate-800 bg-slate-900 transition hover:border-slate-700"
              >
                <div>
                  <div className="relative aspect-video bg-slate-950">
                    {video.thumbnail_url && !failedThumbs[video.id] ? (
                      <img
                        src={resolveMediaUrl(video.thumbnail_url)}
                        alt={video.title}
                        onError={() =>
                          setFailedThumbs((prev) => ({ ...prev, [video.id]: true }))
                        }
                        className="h-full w-full object-cover"
                      />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center text-slate-600">
                        <Film className="h-8 w-8" />
                      </div>
                    )}
                    <span
                      className={`absolute top-2 right-2 rounded px-2 py-0.5 text-[10px] font-semibold uppercase ${
                        video.status === 'processed'
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : 'bg-slate-800/90 text-slate-300'
                      }`}
                    >
                      {video.status}
                    </span>
                    <span className="absolute right-2 bottom-2 rounded bg-black/80 px-1.5 py-0.5 font-mono text-[11px] text-white">
                      {formatDuration(video.duration_seconds)}
                    </span>
                  </div>

                  <div className="p-4 pb-2">
                    <span className="rounded bg-cyan-500/10 px-2 py-0.5 text-[11px] font-medium text-cyan-300">
                      {video.procedure_type.replace(/_/g, ' ')}
                    </span>
                    <h3 className="mt-2 line-clamp-2 text-base font-semibold text-white">
                      {video.title}
                    </h3>
                    {video.description && (
                      <p className="mt-1 line-clamp-2 text-xs text-slate-400">
                        {video.description}
                      </p>
                    )}
                  </div>
                </div>

                <div className="mt-2 space-y-3 border-t border-slate-800 p-4 pt-3">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>
                      {formatFileSize(video.file_size_bytes)}
                      {video.frame_count > 0 ? ` • ${video.frame_count} frames` : ''}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3.5 w-3.5" />
                      {new Date(video.created_at).toLocaleDateString()}
                    </span>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => navigate(`/lessons/${video.id}`)}
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-2 text-xs font-semibold text-slate-950 transition hover:bg-cyan-400"
                    >
                      <PlayCircle className="h-4 w-4" />
                      Open Lesson
                    </button>
                    <button
                      type="button"
                      onClick={() => deleteMutation.mutate(video.id)}
                      disabled={deleteMutation.isPending}
                      title="Delete lesson"
                      className="rounded-lg border border-slate-700 p-2 text-slate-400 transition hover:border-rose-500/50 hover:text-rose-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
