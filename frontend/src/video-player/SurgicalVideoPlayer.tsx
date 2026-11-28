import { useEffect, useRef, useState } from 'react'
import {
  Maximize2,
  Pause,
  Play,
  RotateCcw,
  RotateCw,
  Volume2,
  VolumeX,
} from 'lucide-react'
import { AnnotationOverlayRenderer } from '../annotation-engine/AnnotationOverlayRenderer'
import { formatDuration, resolveMediaUrl } from '../lib/api'
import { useLessonStore } from '../stores/useLessonStore'
import type { VideoAnnotation, VideoLesson } from '../types/video'

const PLAYBACK_SPEEDS = [0.5, 0.75, 1, 1.25, 1.5, 2]

interface SurgicalVideoPlayerProps {
  video: VideoLesson
  annotations?: VideoAnnotation[]
  activeCaption?: { title: string; text: string } | null
  showOverlays?: boolean
  allowDimming?: boolean
  showZoomPanel?: boolean
  authoringMode?: boolean
  onPickRegion?: (region: {
    x: number
    y: number
    width?: number
    height?: number
  }) => void
  onMetadataDetected?: (meta: {
    duration_seconds: number
    width: number
    height: number
  }) => void
}

export function SurgicalVideoPlayer({
  video,
  annotations = [],
  activeCaption = null,
  showOverlays = true,
  allowDimming = true,
  showZoomPanel = true,
  authoringMode = false,
  onPickRegion,
  onMetadataDetected,
}: SurgicalVideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const reportedRef = useRef<string | null>(null)
  const [videoElement, setVideoElement] = useState<HTMLVideoElement | null>(null)
  const [muted, setMuted] = useState(false)
  const [playbackError, setPlaybackError] = useState<string | null>(null)

  const {
    currentTime,
    duration,
    isPlaying,
    playbackRate,
    seekRequest,
    setCurrentTime,
    setDuration,
    setIsPlaying,
    setPlaybackRate,
    resetPlayback,
  } = useLessonStore()

  useEffect(() => {
    resetPlayback()
    setPlaybackError(null)
    reportedRef.current = null
  }, [video.id, resetPlayback])

  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.playbackRate = playbackRate
    }
  }, [playbackRate])

  useEffect(() => {
    const el = videoRef.current
    if (!el || !seekRequest) return
    const maxDur = Number.isFinite(el.duration) && el.duration > 0 ? el.duration : duration
    const clamped =
      maxDur > 0 ? Math.min(seekRequest.timestamp, maxDur) : seekRequest.timestamp
    el.currentTime = Math.max(0, clamped)
    setCurrentTime(Math.max(0, clamped))
  }, [seekRequest, duration, setCurrentTime])

  useEffect(() => {
    return () => {
      const el = videoRef.current
      if (el) {
        el.pause()
        el.removeAttribute('src')
        el.load()
      }
      setIsPlaying(false)
    }
  }, [setIsPlaying])

  const togglePlay = () => {
    const el = videoRef.current
    if (!el) return
    if (el.paused) {
      void el.play()
    } else {
      el.pause()
    }
  }

  const seekTo = (targetSeconds: number) => {
    const el = videoRef.current
    if (!el) return
    const clamped = Math.max(0, Math.min(targetSeconds, el.duration || duration || 0))
    el.currentTime = clamped
    setCurrentTime(clamped)
  }

  const toggleMute = () => {
    const el = videoRef.current
    if (!el) return
    el.muted = !el.muted
    setMuted(el.muted)
  }

  const openFullscreen = () => {
    const el = videoRef.current
    if (!el) return
    if (el.requestFullscreen) {
      void el.requestFullscreen()
    }
  }

  const handleLoadedMetadata = () => {
    const el = videoRef.current
    if (!el) return
    setVideoElement(el)
    const detectedDuration = Number.isFinite(el.duration) ? el.duration : 0
    setDuration(detectedDuration)
    el.playbackRate = playbackRate

    if (
      onMetadataDetected &&
      reportedRef.current !== video.id &&
      detectedDuration > 0 &&
      (video.duration_seconds == null || video.width == null || video.height == null)
    ) {
      reportedRef.current = video.id
      onMetadataDetected({
        duration_seconds: Number(detectedDuration.toFixed(2)),
        width: el.videoWidth,
        height: el.videoHeight,
      })
    }
  }

  const mediaSrc = resolveMediaUrl(video.stream_url)
  const posterSrc = video.thumbnail_url ? resolveMediaUrl(video.thumbnail_url) : undefined
  const effectiveDuration = duration || video.duration_seconds || 0

  return (
    <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900 shadow-lg">
      <div className="relative aspect-video bg-black">
        <video
          ref={(el) => {
            videoRef.current = el
            if (el && el !== videoElement) {
              setVideoElement(el)
            }
          }}
          src={mediaSrc}
          poster={posterSrc}
          crossOrigin="anonymous"
          className="h-full w-full object-contain"
          preload="metadata"
          playsInline
          onClick={togglePlay}
          onLoadedMetadata={handleLoadedMetadata}
          onTimeUpdate={() => {
            if (videoRef.current) {
              setCurrentTime(videoRef.current.currentTime)
            }
          }}
          onPlay={() => setIsPlaying(true)}
          onPause={() => setIsPlaying(false)}
          onEnded={() => setIsPlaying(false)}
          onError={() =>
            setPlaybackError(
              'Unable to decode this video stream in the browser. Standard H.264/AAC MP4 works across all browsers.',
            )
          }
        />

        <AnnotationOverlayRenderer
          annotations={annotations}
          currentTime={currentTime}
          visible={showOverlays}
          allowDimming={allowDimming}
          showZoomPanel={showZoomPanel}
          videoElement={videoElement}
          authoringMode={authoringMode}
          onPickRegion={onPickRegion}
        />

        {playbackError && (
          <div className="absolute inset-0 z-30 flex items-center justify-center bg-slate-950/90 p-6 text-center">
            <p className="max-w-md text-sm text-amber-300">{playbackError}</p>
          </div>
        )}

        {activeCaption && !playbackError && (
          <div className="pointer-events-none absolute inset-x-4 bottom-3 z-20 rounded-lg border border-cyan-500/30 bg-slate-950/85 px-3 py-2 text-center shadow-md backdrop-blur-sm">
            <p className="text-[10px] font-semibold uppercase tracking-wide text-cyan-300">
              {activeCaption.title} (Curriculum-Guided Narration)
            </p>
            <p className="mt-0.5 line-clamp-2 text-xs text-white">{activeCaption.text}</p>
          </div>
        )}
      </div>

      <div className="space-y-3 border-t border-slate-800 bg-slate-900/95 px-4 py-3">
        <input
          type="range"
          min={0}
          max={effectiveDuration > 0 ? effectiveDuration : 100}
          step={0.1}
          value={Math.min(currentTime, effectiveDuration || 100)}
          disabled={effectiveDuration <= 0}
          onChange={(e) => seekTo(Number(e.target.value))}
          aria-label="Seek video timeline"
          className="h-1.5 w-full cursor-pointer accent-cyan-400"
        />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={togglePlay}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 text-sm font-medium text-slate-950 transition hover:bg-cyan-400"
            >
              {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
              {isPlaying ? 'Pause' : 'Play'}
            </button>

            <button
              type="button"
              onClick={() => seekTo(currentTime - 10)}
              title="Rewind 10 seconds"
              className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <RotateCcw className="h-4 w-4" />
            </button>

            <button
              type="button"
              onClick={() => seekTo(currentTime + 10)}
              title="Forward 10 seconds"
              className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <RotateCw className="h-4 w-4" />
            </button>

            <span className="ml-2 font-mono text-xs text-slate-300">
              {formatDuration(currentTime)} / {formatDuration(effectiveDuration)}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-950 p-1">
              {PLAYBACK_SPEEDS.map((speed) => (
                <button
                  key={speed}
                  type="button"
                  onClick={() => setPlaybackRate(speed)}
                  className={`rounded px-2 py-0.5 text-xs font-medium transition ${
                    playbackRate === speed
                      ? 'bg-cyan-500/20 text-cyan-300'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {speed}x
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={toggleMute}
              title={muted ? 'Unmute' : 'Mute'}
              className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              {muted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
            </button>

            <button
              type="button"
              onClick={openFullscreen}
              title="Fullscreen"
              className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <Maximize2 className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
