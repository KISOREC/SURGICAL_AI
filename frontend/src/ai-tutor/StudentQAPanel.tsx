import { type FormEvent, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Eye,
  Film,
  HelpCircle,
  MessageSquare,
  Send,
  Sparkles,
} from 'lucide-react'
import { askInstructor, formatDuration } from '../lib/api'
import { FeatureGateNotice } from '../licensing/LicensingContext'
import { useLessonStore } from '../stores/useLessonStore'
import type { StudentQuestionResponse } from '../types/video'

const QUICK_PROMPTS = [
  'What is the Critical View of Safety?',
  'Explain hepatocystic vs Calot triangle anatomy',
  'Which laparoscopic instruments are used here?',
  'What is the difference between observed events and curriculum knowledge?',
]

export function StudentQAPanel({ videoId }: { videoId: string }) {
  const { currentTime } = useLessonStore()
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState<StudentQuestionResponse | null>(null)

  const askMutation = useMutation({
    mutationFn: (q: string) =>
      askInstructor(videoId, {
        question: q,
        timestamp: Number(currentTime.toFixed(2)),
        use_ollama: true,
      }),
    onSuccess: (res) => {
      setAnswer(res)
    },
  })

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    if (!question.trim()) return
    askMutation.mutate(question.trim())
  }

  return (
    <div className="space-y-3 rounded-xl border border-slate-200 bg-white shadow-xs p-4">
      <div className="flex items-center justify-between">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <MessageSquare className="h-4 w-4 text-cyan-600" />
          Ask Surgical Instructor
        </h2>
        <span className="font-mono text-[11px] text-cyan-700">
          @ {formatDuration(currentTime)}
        </span>
      </div>

      <FeatureGateNotice featureKey="ai_qa" title="AI Surgical Instructor Q&A">
        <div className="flex flex-wrap gap-1.5">
          {QUICK_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => {
                setQuestion(prompt)
                askMutation.mutate(prompt)
              }}
              className="rounded-full border border-slate-300 bg-slate-50 px-2.5 py-1 text-left text-[11px] text-slate-700 transition hover:border-cyan-500/50 hover:text-cyan-800"
            >
              {prompt}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={`Ask about ${formatDuration(currentTime)}...`}
            className="flex-1 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs text-slate-900 placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={askMutation.isPending || !question.trim()}
            className="inline-flex items-center gap-1 rounded-lg bg-cyan-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-cyan-700 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            {askMutation.isPending ? '...' : 'Ask'}
          </button>
        </form>
      </FeatureGateNotice>

      {askMutation.isError && (
        <p className="rounded border border-rose-500/30 bg-rose-500/10 p-2 text-xs text-rose-700">
          Failed to submit question. Verify the backend API is running.
        </p>
      )}

      {answer && (
        <div className="space-y-3 rounded-lg border border-slate-200 bg-slate-50/80 p-3 text-xs">
          <p className="leading-relaxed text-slate-900">{answer.answer_summary}</p>

          <div className="space-y-2 border-t border-slate-200 pt-2 text-[11px]">
            <div>
              <p className="flex items-center gap-1 font-semibold text-slate-800">
                <Film className="h-3 w-3 text-slate-500" />
                Frame Extracted
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-700">
                {answer.frame_extracted.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>

            <div>
              <p className="flex items-center gap-1 font-semibold text-teal-700">
                <Eye className="h-3 w-3" />
                Frame Inspected
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-700">
                {answer.frame_inspected.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>

            <div>
              <p className="flex items-center gap-1 font-semibold text-cyan-700">
                <Sparkles className="h-3 w-3" />
                AI Prediction
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-700">
                {answer.ai_predictions.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>

            <div>
              <p className="flex items-center gap-1 font-semibold text-emerald-700">
                <CheckCircle2 className="h-3 w-3" />
                Educator Verified
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-700">
                {answer.educator_verified.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>

            {answer.established_medical_knowledge.length > 0 && (
              <div>
                <p className="flex items-center gap-1 font-semibold text-indigo-700">
                  <BookOpen className="h-3 w-3" />
                  Established Medical Knowledge (Cited)
                </p>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-700">
                  {answer.established_medical_knowledge.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
            )}

            <div>
              <p className="flex items-center gap-1 font-semibold text-amber-700">
                <AlertTriangle className="h-3 w-3" />
                Uncertain or Unverified
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-amber-800">
                {answer.uncertain_or_unverified.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          </div>

          {answer.references.length > 0 && (
            <div className="border-t border-slate-200 pt-2 text-[10px] text-slate-500">
              <span className="flex items-center gap-1 font-medium text-slate-700">
                <HelpCircle className="h-3 w-3" />
                Sources ({answer.llm_provider}):
              </span>
              {answer.references.map((ref, idx) => (
                <div key={idx} className="mt-0.5">
                  • {ref.source_title} ({ref.page_or_section}) — {ref.license}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
