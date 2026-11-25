import { type FormEvent, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  AlertTriangle,
  BookOpen,
  BookmarkPlus,
  CheckCircle2,
  Eye,
  Film,
  MessageSquare,
  Send,
  Sparkles,
  Square,
  Volume2,
} from 'lucide-react'
import {
  askSimulationInstructor,
  createSimulationNote,
  fetchPhaseModels,
  formatDuration,
} from '../lib/api'
import type {
  SimulationEvidenceSummary,
  SimulationQuestionResponse,
} from '../types/simulation'

interface SimulationInstructorPanelProps {
  sessionId: string | null
  elapsedSeconds: number
  evidence: SimulationEvidenceSummary | null
}

export function SimulationInstructorPanel({
  sessionId,
  elapsedSeconds,
  evidence,
}: SimulationInstructorPanelProps) {
  const queryClient = useQueryClient()
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState<SimulationQuestionResponse | null>(null)
  const [noteTitle, setNoteTitle] = useState('')
  const [noteText, setNoteText] = useState('')
  const [selectedStageIdx, setSelectedStageIdx] = useState(0)
  const [speechSupported] = useState(
    () => typeof window !== 'undefined' && 'speechSynthesis' in window,
  )

  const { data: phaseOverview } = useQuery({
    queryKey: ['phase-models'],
    queryFn: fetchPhaseModels,
  })

  const askMutation = useMutation({
    mutationFn: (q: string) => {
      if (!sessionId) throw new Error('Start or select a simulation session first.')
      return askSimulationInstructor(sessionId, {
        question: q,
        timestamp: Number(elapsedSeconds.toFixed(2)),
        use_ollama: true,
      })
    },
    onSuccess: (res) => setAnswer(res),
  })

  const noteMutation = useMutation({
    mutationFn: () => {
      if (!sessionId) throw new Error('Select a simulation session first.')
      return createSimulationNote(sessionId, {
        timestamp: Number(elapsedSeconds.toFixed(2)),
        title: noteTitle.trim() || undefined,
        note: noteText.trim(),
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

  const stages = phaseOverview?.taxonomy ?? []
  const activeStage = stages[selectedStageIdx]

  const speakStage = (text: string) => {
    if (!speechSupported) return
    window.speechSynthesis.cancel()
    const utter = new SpeechSynthesisUtterance(text)
    utter.rate = 0.98
    window.speechSynthesis.speak(utter)
  }

  const handleAsk = (e: FormEvent) => {
    e.preventDefault()
    if (!question.trim() || !sessionId) return
    askMutation.mutate(question.trim())
  }

  const handleAddNote = (e: FormEvent) => {
    e.preventDefault()
    if (!noteText.trim() || !sessionId) return
    noteMutation.mutate()
  }

  return (
    <div className="space-y-4">
      {/* Live Evidence Boundaries */}
      <div className="space-y-2.5 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
          <Eye className="h-4 w-4 text-cyan-400" />
          Live Evidence Status
        </h2>
        {!evidence ? (
          <p className="text-slate-400">
            Create and start a simulation session to track captured frames and evidence boundaries.
          </p>
        ) : (
          <div className="space-y-2 text-[11px]">
            <div>
              <p className="flex items-center gap-1 font-semibold text-slate-200">
                <Film className="h-3 w-3 text-slate-400" />
                Frame Captured
              </p>
              <p className="mt-0.5 text-slate-300">{evidence.frame_captured[0]}</p>
            </div>
            <div>
              <p className="flex items-center gap-1 font-semibold text-teal-300">
                <Eye className="h-3 w-3" />
                Frame Inspected
              </p>
              {evidence.frame_inspected.map((line, i) => (
                <p key={i} className="mt-0.5 text-slate-300">
                  {line}
                </p>
              ))}
            </div>
            <div>
              <p className="flex items-center gap-1 font-semibold text-cyan-300">
                <Sparkles className="h-3 w-3" />
                AI Prediction
              </p>
              <p className="mt-0.5 text-slate-300">{evidence.ai_predictions[0]}</p>
            </div>
            <div>
              <p className="flex items-center gap-1 font-semibold text-emerald-300">
                <CheckCircle2 className="h-3 w-3" />
                Educator Verified
              </p>
              <p className="mt-0.5 text-slate-300">{evidence.educator_verified[0]}</p>
            </div>
          </div>
        )}
      </div>

      {/* Curriculum-Guided Reference (explicitly non-visual) */}
      <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
            <BookOpen className="h-4 w-4 text-indigo-400" />
            Curriculum-Guided Instructor
          </h2>
          <span className="rounded bg-indigo-500/20 px-2 py-0.5 text-[10px] font-semibold text-indigo-300">
            Educational Reference (Not Live Camera Vision)
          </span>
        </div>

        {stages.length > 0 && activeStage && (
          <div className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <div className="flex flex-wrap gap-1">
              {stages.map((st, idx) => (
                <button
                  key={st.id}
                  type="button"
                  onClick={() => setSelectedStageIdx(idx)}
                  className={`rounded px-2 py-1 text-[10px] font-medium transition ${
                    idx === selectedStageIdx
                      ? 'bg-indigo-500 text-white'
                      : 'bg-slate-900 text-slate-400 hover:text-white'
                  }`}
                >
                  {idx + 1}. {st.display_name}
                </button>
              ))}
            </div>

            <p className="pt-1 font-semibold text-white">
              Stage {selectedStageIdx + 1}: {activeStage.display_name}
            </p>
            <p className="leading-relaxed text-slate-300">
              {activeStage.educational_summary}
            </p>
            <p className="rounded border border-amber-500/25 bg-amber-500/10 px-2 py-1 text-[10px] text-amber-200">
              Curriculum guidance only — this panel does not observe or interpret live webcam activity.
            </p>

            {speechSupported && (
              <div className="flex items-center gap-2 pt-1">
                <button
                  type="button"
                  onClick={() =>
                    speakStage(
                      `Curriculum stage ${selectedStageIdx + 1}: ${activeStage.display_name}. ${activeStage.educational_summary}`,
                    )
                  }
                  className="inline-flex items-center gap-1 rounded bg-emerald-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-emerald-400"
                >
                  <Volume2 className="h-3.5 w-3.5" />
                  Read Curriculum Stage
                </button>
                <button
                  type="button"
                  onClick={() => window.speechSynthesis.cancel()}
                  className="inline-flex items-center gap-1 rounded border border-slate-700 px-2 py-1 text-[11px] text-slate-300 hover:bg-slate-800"
                >
                  <Square className="h-3 w-3" />
                  Stop Audio
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Timestamped Simulation Study Notes */}
      <form
        onSubmit={handleAddNote}
        className="space-y-2 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs"
      >
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 font-semibold text-white">
            <BookmarkPlus className="h-4 w-4 text-amber-400" />
            Timestamped Simulation Note
          </span>
          <span className="font-mono text-[11px] text-cyan-300">
            @ {formatDuration(elapsedSeconds)}
          </span>
        </div>
        <input
          type="text"
          value={noteTitle}
          onChange={(e) => setNoteTitle(e.target.value)}
          placeholder="Label (optional)"
          disabled={!sessionId}
          className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white placeholder:text-slate-500 disabled:opacity-50"
        />
        <div className="flex gap-2">
          <input
            type="text"
            value={noteText}
            onChange={(e) => setNoteText(e.target.value)}
            placeholder={
              sessionId
                ? 'Record simulation observation or question...'
                : 'Create a session first to save notes'
            }
            disabled={!sessionId}
            className="flex-1 rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white placeholder:text-slate-500 disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!sessionId || !noteText.trim() || noteMutation.isPending}
            className="rounded bg-amber-400 px-3 py-1.5 font-semibold text-slate-950 hover:bg-amber-300 disabled:opacity-50"
          >
            Save
          </button>
        </div>
      </form>

      {/* Live Q&A */}
      <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
          <MessageSquare className="h-4 w-4 text-cyan-400" />
          Ask Simulation Instructor
        </h2>
        <form onSubmit={handleAsk} className="flex gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={
              sessionId
                ? 'Ask about anatomy, instruments, or CVS...'
                : 'Create a session to ask questions'
            }
            disabled={!sessionId}
            className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-white placeholder:text-slate-500 disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!sessionId || !question.trim() || askMutation.isPending}
            className="inline-flex items-center gap-1 rounded-lg bg-cyan-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            Ask
          </button>
        </form>

        {answer && (
          <div className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/80 p-3 text-[11px]">
            <p className="text-slate-100">{answer.answer_summary}</p>
            <div className="border-t border-slate-800 pt-2 text-amber-200/90">
              <p className="flex items-center gap-1 font-semibold text-amber-300">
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
