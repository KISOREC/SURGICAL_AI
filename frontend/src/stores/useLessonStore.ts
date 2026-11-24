import { create } from 'zustand'

interface SeekRequest {
  timestamp: number
  seq: number
}

interface LessonPlayerState {
  currentTime: number
  duration: number
  isPlaying: boolean
  playbackRate: number
  seekRequest: SeekRequest | null
  setCurrentTime: (time: number) => void
  setDuration: (duration: number) => void
  setIsPlaying: (playing: boolean) => void
  setPlaybackRate: (rate: number) => void
  requestSeek: (timestamp: number) => void
  resetPlayback: () => void
}

export const useLessonStore = create<LessonPlayerState>((set) => ({
  currentTime: 0,
  duration: 0,
  isPlaying: false,
  playbackRate: 1,
  seekRequest: null,
  setCurrentTime: (currentTime) => set({ currentTime }),
  setDuration: (duration) => set({ duration }),
  setIsPlaying: (isPlaying) => set({ isPlaying }),
  setPlaybackRate: (playbackRate) => set({ playbackRate }),
  requestSeek: (timestamp) =>
    set((state) => ({
      seekRequest: {
        timestamp: Math.max(0, timestamp),
        seq: (state.seekRequest?.seq ?? 0) + 1,
      },
    })),
  resetPlayback: () =>
    set({
      currentTime: 0,
      duration: 0,
      isPlaying: false,
      playbackRate: 1,
      seekRequest: null,
    }),
}))
