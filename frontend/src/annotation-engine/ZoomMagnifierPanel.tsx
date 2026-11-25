import { useEffect, useRef } from 'react'
import { ZoomIn } from 'lucide-react'
import type { VideoAnnotation } from '../types/video'

interface ZoomMagnifierPanelProps {
  videoElement: HTMLVideoElement | null
  annotation: VideoAnnotation
  currentTime: number
}

export function ZoomMagnifierPanel({
  videoElement,
  annotation,
  currentTime,
}: ZoomMagnifierPanelProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    const target = annotation.target
    if (!canvas || !videoElement || !target) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let rafId = 0
    const draw = () => {
      const vw = videoElement.videoWidth
      const vh = videoElement.videoHeight
      if (vw > 0 && vh > 0) {
        const boxW = Math.max(0.08, target.width ?? 0.22)
        const boxH = Math.max(0.08, target.height ?? 0.22)
        const sx = Math.max(0, Math.min(vw - 1, target.x * vw))
        const sy = Math.max(0, Math.min(vh - 1, target.y * vh))
        const sw = Math.max(16, Math.min(vw - sx, boxW * vw))
        const sh = Math.max(16, Math.min(vh - sy, boxH * vh))

        ctx.clearRect(0, 0, canvas.width, canvas.height)
        ctx.drawImage(videoElement, sx, sy, sw, sh, 0, 0, canvas.width, canvas.height)
      }
      if (!videoElement.paused && !videoElement.ended) {
        rafId = requestAnimationFrame(draw)
      }
    }

    draw()
    return () => {
      if (rafId) cancelAnimationFrame(rafId)
    }
  }, [videoElement, annotation, currentTime])

  return (
    <div className="w-60 overflow-hidden rounded-lg border border-cyan-400/60 bg-slate-950/95 shadow-xl backdrop-blur">
      <div className="flex items-center justify-between border-b border-slate-800 px-2.5 py-1.5 text-[10px]">
        <span className="flex items-center gap-1 font-semibold text-cyan-300">
          <ZoomIn className="h-3 w-3" />
          Magnified Region ({annotation.zoom_factor.toFixed(1)}x)
        </span>
        <span className="font-mono text-slate-400">{annotation.source}</span>
      </div>
      <canvas
        ref={canvasRef}
        width={240}
        height={135}
        className="block h-28 w-full bg-black object-cover"
      />
      <div className="space-y-0.5 p-2 text-[11px]">
        <p className="font-semibold text-white">{annotation.label}</p>
        {annotation.explanation && (
          <p className="line-clamp-3 text-[10px] leading-snug text-slate-300">
            {annotation.explanation}
          </p>
        )}
      </div>
    </div>
  )
}
