import { useState } from 'react'
import { BookOpen, CheckCircle2, ClipboardCheck, XCircle } from 'lucide-react'
import type { KnowledgeReference, SelfCheckQuestion } from '../types/video'

export function SelfCheckQuizPanel({
  questions,
  references,
}: {
  questions: SelfCheckQuestion[]
  references: KnowledgeReference[]
}) {
  const [selected, setSelected] = useState<Record<string, number>>({})

  return (
    <div className="space-y-4">
      <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
          <ClipboardCheck className="h-4 w-4 text-cyan-400" />
          Self-Check Review Questions
        </h2>

        {questions.length === 0 ? (
          <p className="text-xs text-slate-400">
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
                  className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs"
                >
                  <p className="font-medium text-slate-100">
                    {qIdx + 1}. {q.question}
                  </p>
                  <div className="space-y-1.5">
                    {q.options.map((opt, optIdx) => {
                      const isChosen = choice === optIdx
                      return (
                        <button
                          key={optIdx}
                          type="button"
                          onClick={() =>
                            setSelected((prev) => ({ ...prev, [q.id]: optIdx }))
                          }
                          className={`w-full rounded border px-2.5 py-1.5 text-left text-[11px] transition ${
                            isChosen
                              ? optIdx === q.correct_index
                                ? 'border-emerald-500/60 bg-emerald-500/15 text-emerald-200'
                                : 'border-rose-500/60 bg-rose-500/15 text-rose-200'
                              : 'border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-600'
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
                          ? 'bg-emerald-500/10 text-emerald-200'
                          : 'bg-amber-500/10 text-amber-200'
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
        <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900 p-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
            <BookOpen className="h-4 w-4 text-cyan-400" />
            Educational References
          </h2>
          <ul className="space-y-2 text-[11px] text-slate-300">
            {references.map((ref, idx) => (
              <li
                key={idx}
                className="rounded border border-slate-800 bg-slate-950/60 p-2"
              >
                <p className="font-medium text-white">{ref.source_title}</p>
                <p className="text-slate-400">
                  {ref.author} • {ref.page_or_section} • {ref.license}
                </p>
                <a
                  href={ref.url_or_identifier}
                  target="_blank"
                  rel="noreferrer"
                  className="text-cyan-400 hover:underline"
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
