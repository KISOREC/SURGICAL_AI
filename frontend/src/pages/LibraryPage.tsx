import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Calendar, Film, Filter, PlayCircle, Search, Trash2, Upload } from 'lucide-react'
import { useNavigate, useSearchParams } from 'react-router-dom'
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
  const [searchParams, setSearchParams] = useSearchParams()
  const queryClient = useQueryClient()

  const [failedThumbs, setFailedThumbs] = useState<Record<string, boolean>>({})
  const [showUploader, setShowUploader] = useState(true)
  const [searchText, setSearchText] = useState(() => searchParams.get('q') ?? '')
  const [statusFilter, setStatusFilter] = useState<'all' | 'processed' | 'uploaded'>('all')
  const [sourceFilter, setSourceFilter] = useState<'all' | 'upload' | 'live_simulation'>('all')

  const { data, isLoading, isError } = useQuery({
    queryKey: ['videos'],
    queryFn: fetchVideos,
  })

  const deleteMutation = useMutation({
    mutationFn: deleteVideo,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['videos'] })
      void queryClient.invalidateQueries({ queryKey: ['dashboard-summary'] })
    },
  })

  const filteredItems = useMemo(() => {
    const items = data?.items ?? []
    const q = searchText.trim().toLowerCase()
    return items.filter((vid) => {
      if (statusFilter !== 'all' && vid.status !== statusFilter) return false
      if (sourceFilter !== 'all' && vid.source_type !== sourceFilter) return false
      if (!q) return true
      return (
        vid.title.toLowerCase().includes(q) ||
        vid.procedure_type.toLowerCase().includes(q) ||
        vid.original_filename.toLowerCase().includes(q)
      )
    })
  }, [data?.items, searchText, statusFilter, sourceFilter])

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Surgical Video Library</h2>
          <p className="mt-1 text-xs text-slate-400">
            Browse stored procedure videos and recorded simulations, inspect processing status, or
            upload new MP4/MOV recordings.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowUploader((prev) => !prev)}
          className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-3.5 py-2 text-xs font-semibold text-slate-950 transition hover:bg-cyan-400"
        >
          <Upload className="h-3.5 w-3.5" />
          {showUploader ? 'Hide Upload Panel' : 'Upload New Video'}
        </button>
      </section>

      {showUploader && (
        <FeatureGateNotice featureKey="video_upload" title="Video Upload & Frame Processing">
          <VideoUploadCard onUploaded={(videoId) => navigate(`/lessons/${videoId}`)} />
        </FeatureGateNotice>
      )}

      {/* Search & Filters */}
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800/80 bg-[#0b1322] p-3.5 text-xs">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
          <input
            type="search"
            value={searchText}
            onChange={(e) => {
              const next = e.target.value
              setSearchText(next)
              if (next) setSearchParams({ q: next })
              else setSearchParams({})
            }}
            placeholder="Filter by title, procedure, or filename..."
            aria-label="Filter videos"
            className="w-full rounded-lg border border-slate-800 bg-slate-950 py-1.5 pr-3 pl-9 text-xs text-white placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Filter className="h-3.5 w-3.5 text-slate-400" />
          <select
            aria-label="Filter by processing status"
            value={statusFilter}
            onChange={(e) =>
              setStatusFilter(e.target.value as 'all' | 'processed' | 'uploaded')
            }
            className="rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-500 focus:outline-none"
          >
            <option value="all">All Statuses</option>
            <option value="processed">Processed</option>
            <option value="uploaded">Uploaded (Pending)</option>
          </select>

          <select
            aria-label="Filter by source type"
            value={sourceFilter}
            onChange={(e) =>
              setSourceFilter(e.target.value as 'all' | 'upload' | 'live_simulation')
            }
            className="rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-500 focus:outline-none"
          >
            <option value="all">All Sources</option>
            <option value="upload">Uploaded Videos</option>
            <option value="live_simulation">Simulation Recordings</option>
          </select>

          <span className="ml-1 font-mono text-[11px] text-slate-400">
            {filteredItems.length} of {data?.total ?? 0}
          </span>
        </div>
      </section>

      <section className="space-y-4">
        {isLoading && (
          <div className="rounded-2xl border border-slate-800 bg-[#0b1322] p-8 text-center text-sm text-slate-400">
            Loading surgical video library...
          </div>
        )}

        {isError && (
          <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-sm text-rose-300">
            Could not load stored videos from the local backend API on port 8000.
          </div>
        )}

        {data && filteredItems.length === 0 && (
          <div className="rounded-2xl border border-dashed border-slate-800 bg-[#0b1322]/60 p-10 text-center">
            <Film className="mx-auto h-8 w-8 text-slate-500" />
            <p className="mt-3 text-sm font-medium text-slate-300">
              {data.items.length === 0 ? 'No videos uploaded yet' : 'No matching videos'}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {data.items.length === 0
                ? 'Upload an MP4 or MOV file above to begin frame extraction and lesson creation.'
                : 'Clear or adjust the search and filter controls above.'}
            </p>
          </div>
        )}

        {filteredItems.length > 0 && (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {filteredItems.map((video) => (
              <article
                key={video.id}
                className="flex flex-col justify-between overflow-hidden rounded-2xl border border-slate-800/80 bg-[#0b1322] transition hover:border-cyan-500/40"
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

                    <div className="absolute top-2.5 left-2.5 flex items-center gap-1.5">
                      {video.source_type === 'live_simulation' && (
                        <span className="rounded-md bg-emerald-500/20 px-2 py-0.5 text-[10px] font-semibold text-emerald-200 backdrop-blur">
                          Live Simulation
                        </span>
                      )}
                    </div>

                    <span
                      className={`absolute top-2.5 right-2.5 rounded-md px-2 py-0.5 text-[10px] font-semibold uppercase backdrop-blur ${
                        video.status === 'processed'
                          ? 'bg-emerald-500/20 text-emerald-200'
                          : 'bg-slate-800/90 text-slate-300'
                      }`}
                    >
                      {video.status}
                    </span>

                    <span className="absolute right-2.5 bottom-2.5 rounded bg-black/80 px-1.5 py-0.5 font-mono text-[11px] text-white">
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

                <div className="mt-2 space-y-3 border-t border-slate-800/80 p-4 pt-3">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>
                      {formatFileSize(video.file_size_bytes)}
                      {video.frame_count > 0 ? ` • ${video.frame_count} frames` : ''}
                      {video.width && video.height ? ` • ${video.width}×${video.height}` : ''}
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
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-cyan-500 px-3 py-2 text-xs font-semibold text-slate-950 transition hover:bg-cyan-400"
                    >
                      <PlayCircle className="h-4 w-4" />
                      Open Lesson
                    </button>
                    <button
                      type="button"
                      onClick={() => deleteMutation.mutate(video.id)}
                      disabled={deleteMutation.isPending}
                      title="Delete lesson"
                      aria-label={`Delete ${video.title}`}
                      className="rounded-xl border border-slate-700 p-2 text-slate-400 transition hover:border-rose-500/50 hover:text-rose-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
