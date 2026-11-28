import { useEffect, useState } from 'react'
import {
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  RotateCcw,
  XCircle,
} from 'lucide-react'
import type { KnowledgeReference, SelfCheckQuestion } from '../types/video'

export function SelfCheckQuizPanel({
  videoId,
  questions,
  references,
}: {
  videoId: string
  questions: SelfCheckQuestion[]
  references: KnowledgeReference[]
}) {
  const storageKey = `surgical_ai_quiz_${videoId}`
  const [selected, setSelected] = useState<Record<string, number>>(() => {
    try {
      const raw = localStorage.getItem(storageKey)
      return raw ? (JSON.parse(raw) as Record<string, number>) : {}
    } catch {
      return {}
    }
  })

  useEffect(() => {
    try {
      const raw = localStorage.getItem(storageKey)
      setSelected(raw ? (JSON.parse(raw) as Record<string, number>) : {})
    } catch {
      setSelected({})
    }
  }, [storageKey])

  const handleSelect = (questionId: string, optionIndex: number) => {
    setSelected((prev) => {
      const next = { ...prev, [questionId]: optionIndex }
      try {
        localStorage.setItem(storageKey, JSON.stringify(next))
      } catch {
        // Ignore storage quota errors
      }
      return next
    })
  }

  const handleReset = () => {
    setSelected({})
    try {
      localStorage.removeItem(storageKey)
    } catch {
      // Ignore storage errors
    }
  }

  const answeredCount = questions.filter((q) => selected[q.id] !== undefined).length
  const correctCount = questions.filter(
    (q) => selected[q.id] === q.correct_index,
  ).length
  const scorePercent =
    questions.length > 0 ? Math.round((correctCount / questions.length) * 100) : 0

  return (
    <div className="space-y-4">
      <div className="space-y-3 rounded-xl border border-slate-200 bg-white shadow-xs p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <ClipboardCheck className="h-4 w-4 text-cyan-600" />
            Self-Check Review Questions
          </h2>
          {questions.length > 0 && (
            <div className="flex items-center gap-2">
              <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-cyan-700">
                Score: {correctCount}/{questions.length} ({scorePercent}%)
              </span>
              {answeredCount > 0 && (
                <button
                  type="button"
                  onClick={handleReset}
                  title="Reset quiz answers"
                  className="rounded border border-slate-300 p-1 text-slate-500 hover:text-slate-900"
                >
                  <RotateCcw className="h-3 w-3" />
                </button>
              )}
            </div>
          )}
        </div>

        {questions.length === 0 ? (
          <p className="text-xs text-slate-500">
            Generate the lesson to load procedure-aligned self-check questions.
          </p>
        ) : (
          <div className="space-y-4">
            {questions.map((q, qIdx) => {
              const choice = selected[q.id]
              const answered = choice !== undefined
              const correct = choice === q.correct_index
              return (
                <div
                  key={q.id}
                  className="space-y-2 rounded-lg border border-slate-200 bg-slate-50/60 p-3 text-xs"
                >
                  <p className="font-medium text-slate-900">
                    {qIdx + 1}. {q.question}
                  </p>
                  <div className="space-y-1.5">
                    {q.options.map((opt, optIdx) => {
                      const isChosen = choice === optIdx
                      return (
                        <button
                          key={optIdx}
                          type="button"
                          onClick={() => handleSelect(q.id, optIdx)}
                          className={`w-full rounded border px-2.5 py-1.5 text-left text-[11px] transition ${
                            isChosen
                              ? optIdx === q.correct_index
                                ? 'border-emerald-500/60 bg-emerald-500/15 text-emerald-800'
                                : 'border-rose-500/60 bg-rose-500/15 text-rose-800'
                              : 'border-slate-200 bg-white shadow-xs text-slate-700 hover:border-slate-600'
                          }`}
                        >
                          {opt}
                        </button>
                      )
                    })}
                  </div>
                  {answered && (
                    <div
                      className={`flex items-start gap-1.5 rounded p-2 text-[11px] ${
                        correct
                          ? 'bg-emerald-500/10 text-emerald-800'
                          : 'bg-amber-500/10 text-amber-800'
                      }`}
                    >
                      {correct ? (
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      ) : (
                        <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      )}
                      <span>{q.explanation}</span>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>

      {references.length > 0 && (
        <div className="space-y-2 rounded-xl border border-slate-200 bg-white shadow-xs p-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <BookOpen className="h-4 w-4 text-cyan-600" />
            Educational References
          </h2>
          <ul className="space-y-2 text-[11px] text-slate-700">
            {references.map((ref, idx) => (
              <li
                key={idx}
                className="rounded border border-slate-200 bg-slate-50/60 p-2"
              >
                <p className="font-medium text-slate-900">{ref.source_title}</p>
                <p className="text-slate-500">
                  {ref.author} • {ref.page_or_section} • {ref.license}
                </p>
                <a
                  href={ref.url_or_identifier}
                  target="_blank"
                  rel="noreferrer"
                  className="text-cyan-600 hover:underline"
                >
                  {ref.url_or_identifier}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
