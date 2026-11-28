import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Compass,
  RotateCcw,
  X,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { JUDGE_DEMO_STEPS, useDemoStore } from '../stores/useDemoStore'

export function GuidedDemoDrawer() {
  const navigate = useNavigate()
  const {
    isOpen,
    activeStepIndex,
    completedSteps,
    closeDrawer,
    setStep,
    markCompleted,
    resetDemo,
  } = useDemoStore()

  if (!isOpen) return null

  const current = JUDGE_DEMO_STEPS[activeStepIndex] ?? JUDGE_DEMO_STEPS[0]

  const goToStep = (idx: number) => {
    const target = JUDGE_DEMO_STEPS[idx]
    if (!target) return
    setStep(idx)
    navigate(target.route)
  }

  return (
    <aside
      aria-label="Guided Product Demonstration"
      className="fixed right-4 bottom-4 z-50 w-96 max-w-[calc(100vw-2rem)] rounded-2xl border border-cyan-500/35 bg-[#0b1322]/95 p-4 shadow-2xl shadow-cyan-950/50 backdrop-blur-xl"
    >
      <div className="flex items-start justify-between gap-2 border-b border-slate-800 pb-3">
        <div className="flex items-center gap-2">
          <div className="rounded-lg bg-cyan-500/15 p-1.5 text-cyan-300">
            <Compass className="h-4 w-4" />
          </div>
          <div>
            <p className="text-[10px] font-semibold tracking-wider text-cyan-300 uppercase">
              Product Presentation Mode
            </p>
            <h2 className="text-sm font-semibold text-white">
              Step {current.step} of {JUDGE_DEMO_STEPS.length}: {current.title}
            </h2>
          </div>
        </div>
        <button
          type="button"
          onClick={closeDrawer}
          aria-label="Close guided demo"
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="mt-3 space-y-2.5 text-xs">
        <p className="leading-relaxed text-slate-200">{current.subtitle}</p>
        <div className="rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2 text-[11px] text-cyan-200/90">
          Presenter Tip: {current.hint}
        </div>

        <div className="flex items-center gap-1 pt-1">
          {JUDGE_DEMO_STEPS.map((item, idx) => {
            const done = completedSteps.includes(item.step)
            const active = idx === activeStepIndex
            return (
              <button
                key={item.step}
                type="button"
                onClick={() => goToStep(idx)}
                title={`${item.step}. ${item.title}`}
                className={`h-2 flex-1 rounded-full transition ${
                  active
                    ? 'bg-cyan-400'
                    : done
                      ? 'bg-emerald-400/80'
                      : 'bg-slate-800 hover:bg-slate-700'
                }`}
              />
            )
          })}
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-3 text-xs">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => goToStep(Math.max(0, activeStepIndex - 1))}
            disabled={activeStepIndex === 0}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-slate-300 hover:bg-slate-800 disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            Prev
          </button>
          <button
            type="button"
            onClick={() => {
              markCompleted(current.step)
              if (activeStepIndex + 1 < JUDGE_DEMO_STEPS.length) {
                goToStep(activeStepIndex + 1)
              }
            }}
            className="inline-flex items-center gap-1 rounded-lg bg-cyan-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-cyan-400"
          >
            {activeStepIndex + 1 < JUDGE_DEMO_STEPS.length ? (
              <>
                Open Next
                <ChevronRight className="h-3.5 w-3.5" />
              </>
            ) : (
              <>
                <CheckCircle2 className="h-3.5 w-3.5" />
                Finish Demo
              </>
            )}
          </button>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => navigate(current.route)}
            className="rounded-lg border border-slate-700 px-2.5 py-1.5 text-[11px] text-cyan-300 hover:bg-slate-800"
          >
            Go to Screen
          </button>
          <button
            type="button"
            onClick={resetDemo}
            title="Reset demo progress"
            className="rounded-lg border border-slate-800 p-1.5 text-slate-400 hover:text-white"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </aside>
  )
}
