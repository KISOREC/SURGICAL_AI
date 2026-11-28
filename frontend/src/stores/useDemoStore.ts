import { create } from 'zustand'

export interface DemoStepItem {
  step: number
  title: string
  subtitle: string
  route: string
  hint: string
}

export const JUDGE_DEMO_STEPS: DemoStepItem[] = [
  {
    step: 1,
    title: 'Product Overview',
    subtitle: 'Review live database counts, capability transparency, and judge authorization.',
    route: '/',
    hint: 'Show real uploaded counts, recent sessions, and the Judge Demo Edition badge.',
  },
  {
    step: 2,
    title: 'Upload Educational Video',
    subtitle: 'Open Video Library to upload a surgical or simulation MP4/MOV recording.',
    route: '/library',
    hint: 'Upload an MP4/MOV or open an existing saved cholecystectomy video.',
  },
  {
    step: 3,
    title: 'Generate Narrated Lesson',
    subtitle: 'Generate a curriculum-guided 7-stage structured lesson with offline TTS WAV audio.',
    route: '/workspace',
    hint: 'Open the AI Instructor tab and click Generate / Regenerate Lesson.',
  },
  {
    step: 4,
    title: 'Inspect Frames & Timeline',
    subtitle: 'Scrub FFmpeg timestamped frames, add study bookmarks, and inspect overlay regions.',
    route: '/workspace',
    hint: 'Click any frame thumbnail on the timeline to jump playback cleanly.',
  },
  {
    step: 5,
    title: 'Ask the Surgical Instructor',
    subtitle: 'Submit a timestamped question grounded in cited medical references and 4 evidence lanes.',
    route: '/workspace',
    hint: 'Open Ask Instructor tab and verify Frame Extracted vs Frame Inspected vs AI Prediction separation.',
  },
  {
    step: 6,
    title: 'Complete Self-Assessment',
    subtitle: 'Answer curriculum-aligned MCQs with persistent scoring and cited rationales.',
    route: '/assessments',
    hint: 'Select an answer choice to view real-time explanation and score calculation.',
  },
  {
    step: 7,
    title: 'Open Live Simulation Studio',
    subtitle: 'Initialize webcam / box-trainer camera preview with decoupled frame sampling.',
    route: '/simulation',
    hint: 'Select a camera, start preview, and create a new simulation session.',
  },
  {
    step: 8,
    title: 'Start Simulation Recording',
    subtitle: 'Confirm local recording consent and capture frames alongside session notes.',
    route: '/simulation',
    hint: 'Check local consent, start session, and record simulation video locally.',
  },
  {
    step: 9,
    title: 'Play Live Instructor Narration',
    subtitle: 'Trigger shared-clock curriculum stage narration and captions during simulation.',
    route: '/simulation',
    hint: 'Trigger any curriculum stage to synthesize WAV audio anchored to session clock.',
  },
  {
    step: 10,
    title: 'Synchronized Post-Session Replay',
    subtitle: 'Open saved simulation session for lockstep audio/captions replay and combined MP4 export.',
    route: '/replay',
    hint: 'Verify original video remains untouched alongside synced captions and MP4 export.',
  },
]

interface DemoState {
  isOpen: boolean
  activeStepIndex: number
  completedSteps: number[]
  openDrawer: () => void
  closeDrawer: () => void
  setStep: (idx: number) => void
  markCompleted: (stepNum: number) => void
  resetDemo: () => void
}

export const useDemoStore = create<DemoState>((set) => ({
  isOpen: false,
  activeStepIndex: 0,
  completedSteps: [],
  openDrawer: () => set({ isOpen: true }),
  closeDrawer: () => set({ isOpen: false }),
  setStep: (idx) =>
    set({
      activeStepIndex: Math.max(0, Math.min(idx, JUDGE_DEMO_STEPS.length - 1)),
    }),
  markCompleted: (stepNum) =>
    set((s) => ({
      completedSteps: s.completedSteps.includes(stepNum)
        ? s.completedSteps
        : [...s.completedSteps, stepNum],
    })),
  resetDemo: () => set({ activeStepIndex: 0, completedSteps: [] }),
}))
