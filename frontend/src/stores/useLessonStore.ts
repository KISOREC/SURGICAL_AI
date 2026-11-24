import { create } from 'zustand'

interface LessonPlayerState {
  currentTime: number
  duration: number
  isPlaying: boolean
  playbackRate: number
  setCurrentTime: (time: number) => void
  setDuration: (duration: number) => void
  setIsPlaying: (playing: boolean) => void
  setPlaybackRate: (rate: number) => void
  resetPlayback: () => void
}

export const useLessonStore = create<LessonPlayerState>((set) => ({
  currentTime: 0,
  duration: 0,
  isPlaying: false,
  playbackRate: 1,
  setCurrentTime: (currentTime) => set({ currentTime }),
  setDuration: (duration) => set({ duration }),
  setIsPlaying: (isPlaying) => set({ isPlaying }),
  setPlaybackRate: (playbackRate) => set({ playbackRate }),
  resetPlayback: () => set({ currentTime: 0, duration: 0, isPlaying: false, playbackRate: 1 }),
}))
