import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ClipboardCheck, Film, PlayCircle, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import { SelfCheckQuizPanel } from '../assessments/SelfCheckQuizPanel'
import { fetchLesson, fetchVideos, generateLesson } from '../lib/api'
import { FeatureGateNotice } from '../licensing/LicensingContext'

export function AssessmentsPage() {
  const queryClient = useQueryClient()
  const { data: videosData, isLoading: videosLoading } = useQuery({
    queryKey: ['videos'],
    queryFn: fetchVideos,
  })

  const [selectedVideoId, setSelectedVideoId] = useState<string>('')
  const effectiveVideoId = selectedVideoId || videosData?.items[0]?.id || ''

  const { data: lessonData, isLoading: lessonLoading } = useQuery({
    queryKey: ['lesson', effectiveVideoId],
    queryFn: () => fetchLesson(effectiveVideoId),
    enabled: Boolean(effectiveVideoId),
  })

  const generateMutation = useMutation({
    mutationFn: () =>
      generateLesson(effectiveVideoId, {
        synthesize_audio: true,
        use_ollama: true,
      }),
    onSuccess: (updated) => {
      queryClient.setQueryData(['lesson', effectiveVideoId], updated)
    },
  })

  const videos = videosData?.items ?? []

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white shadow-xs p-5">
        <div>
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900">
            <ClipboardCheck className="h-5 w-5 text-cyan-600" />
            Self-Assessment Center
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Test surgical anatomy and procedural comprehension per lesson. Answers and scores
            persist locally per video with cited curriculum rationales.
          </p>
        </div>

        {videos.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              aria-label="Select lesson for assessment"
              value={effectiveVideoId}
              onChange={(e) => setSelectedVideoId(e.target.value)}
              className="max-w-xs rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs text-slate-900 focus:border-cyan-500 focus:outline-none"
            >
              {videos.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.title}
                </option>
              ))}
            </select>
            <Link
              to={`/lessons/${effectiveVideoId}`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 px-3 py-2 text-xs font-medium text-cyan-700 hover:bg-slate-100"
            >
              <PlayCircle className="h-3.5 w-3.5" />
              Open Lesson
            </Link>
          </div>
        )}
      </section>

      {videosLoading && (
        <div className="rounded-2xl border border-slate-200 bg-white shadow-xs p-8 text-center text-sm text-slate-500">
          Loading available lesson assessments...
        </div>
      )}

      {!videosLoading && videos.length === 0 && (
        <div className="rounded-2xl border border-dashed border-slate-200 bg-white/95 shadow-xs p-10 text-center">
          <Film className="mx-auto h-9 w-9 text-slate-500" />
          <p className="mt-3 text-sm font-medium text-slate-800">
            Upload a video to unlock curriculum self-assessments
          </p>
          <Link
            to="/library"
            className="mt-4 inline-flex rounded-xl bg-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-700"
          >
            Go to Video Library
          </Link>
        </div>
      )}

      {effectiveVideoId && (
        <div className="space-y-4">
          {!lessonLoading && (lessonData?.questions?.length ?? 0) === 0 && (
            <FeatureGateNotice
              featureKey="lesson_generation"
              title="Generate Lesson Assessment Questions"
            >
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-cyan-500/30 bg-cyan-500/10 p-4 text-xs">
                <p className="text-slate-800">
                  Generate the curriculum-guided lesson for this video to load all self-check
                  questions and references.
                </p>
                <button
                  type="button"
                  onClick={() => generateMutation.mutate()}
                  disabled={generateMutation.isPending}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-1.5 font-semibold text-white hover:bg-cyan-700 disabled:opacity-50"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  {generateMutation.isPending ? 'Generating...' : 'Load Lesson Questions'}
                </button>
              </div>
            </FeatureGateNotice>
          )}

          <SelfCheckQuizPanel
            videoId={effectiveVideoId}
            questions={lessonData?.questions ?? []}
            references={lessonData?.references ?? []}
          />
        </div>
      )}
    </div>
  )
}
