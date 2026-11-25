import { type MouseEvent, useId, useState } from 'react'
import { AlertCircle } from 'lucide-react'
import type { AnnotationCategory, VideoAnnotation } from '../types/video'
import { ZoomMagnifierPanel } from './ZoomMagnifierPanel'

const CATEGORY_COLORS: Record<AnnotationCategory, string> = {
  anatomy: '#34d399',
  instrument: '#38bdf8',
  region: '#fbbf24',
  safety_callout: '#f59e0b',
}

interface AnnotationOverlayRendererProps {
  annotations: VideoAnnotation[]
  currentTime: number
  visible: boolean
  allowDimming: boolean
  showZoomPanel: boolean
  videoElement: HTMLVideoElement | null
  authoringMode: boolean
  onPickRegion?: (region: {
    x: number
    y: number
    width?: number
    height?: number
  }) => void
}

export function AnnotationOverlayRenderer({
  annotations,
  currentTime,
  visible,
  allowDimming,
  showZoomPanel,
  videoElement,
  authoringMode,
  onPickRegion,
}: AnnotationOverlayRendererProps) {
  const maskId = useId()
  const [dragStart, setDragStart] = useState<{ x: number; y: number } | null>(null)
  const [dragCurrent, setDragCurrent] = useState<{ x: number; y: number } | null>(null)

  const active = visible
    ? annotations.filter(
        (ann) => currentTime >= ann.timestamp && currentTime <= ann.timestamp + ann.duration,
      )
    : []

  const spatialAnnotations = active.filter((ann) => ann.target !== null && ann.type !== 'callout')
  const calloutAnnotations = active.filter((ann) => ann.type === 'callout' || ann.target === null)
  const dimTargets = allowDimming
    ? spatialAnnotations.filter((ann) => ann.dim_background && ann.target)
    : []
  const zoomTarget = showZoomPanel
    ? spatialAnnotations.find((ann) => ann.type === 'zoom_panel' && ann.target)
    : undefined

  const toNormalized = (e: MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
    const y = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height))
    return { x: Number(x.toFixed(4)), y: Number(y.toFixed(4)) }
  }

  const handleMouseDown = (e: MouseEvent<HTMLDivElement>) => {
    if (!authoringMode) return
    e.stopPropagation()
    const pt = toNormalized(e)
    setDragStart(pt)
    setDragCurrent(pt)
  }

  const handleMouseMove = (e: MouseEvent<HTMLDivElement>) => {
    if (!authoringMode || !dragStart) return
    setDragCurrent(toNormalized(e))
  }

  const handleMouseUp = (e: MouseEvent<HTMLDivElement>) => {
    if (!authoringMode || !dragStart) return
    e.stopPropagation()
    const end = toNormalized(e)
    const dx = Math.abs(end.x - dragStart.x)
    const dy = Math.abs(end.y - dragStart.y)
    if (dx > 0.025 && dy > 0.025) {
      onPickRegion?.({
        x: Number(Math.min(dragStart.x, end.x).toFixed(4)),
        y: Number(Math.min(dragStart.y, end.y).toFixed(4)),
        width: Number(dx.toFixed(4)),
        height: Number(dy.toFixed(4)),
      })
    } else {
      onPickRegion?.({ x: end.x, y: end.y })
    }
    setDragStart(null)
    setDragCurrent(null)
  }

  return (
    <div
      onMouseDown={handleMouseDown}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
      className={`absolute inset-0 z-10 overflow-hidden ${
        authoringMode ? 'cursor-crosshair pointer-events-auto' : 'pointer-events-none'
      }`}
    >
      {/* Normalized 0..100 SVG Canvas */}
      <svg
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        className="h-full w-full"
      >
        <defs>
          <marker
            id={`${maskId}-arrow`}
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="4.5"
            markerHeight="4.5"
            orient="auto-start-reverse"
          >
            <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="context-stroke" />
          </marker>

          {dimTargets.length > 0 && (
            <mask id={maskId}>
              <rect x="0" y="0" width="100" height="100" fill="white" />
              {dimTargets.map((ann) => {
                const t = ann.target!
                if (t.width && t.height) {
                  return (
                    <rect
                      key={ann.id}
                      x={t.x * 100}
                      y={t.y * 100}
                      width={t.width * 100}
                      height={t.height * 100}
                      rx="1.5"
                      fill="black"
                    />
                  )
                }
                return (
                  <circle
                    key={ann.id}
                    cx={t.x * 100}
                    cy={t.y * 100}
                    r="11"
                    fill="black"
                  />
                )
              })}
            </mask>
          )}
        </defs>

        {dimTargets.length > 0 && (
          <rect
            x="0"
            y="0"
            width="100"
            height="100"
            fill="rgba(2, 6, 23, 0.58)"
            mask={`url(#${maskId})`}
          />
        )}

        {spatialAnnotations.map((ann) => {
          const t = ann.target!
          const color = CATEGORY_COLORS[ann.category] ?? '#38bdf8'

          if (ann.type === 'box' || ann.type === 'zoom_panel') {
            const x = t.x * 100
            const y = t.y * 100
            const w = (t.width ?? 0.2) * 100
            const h = (t.height ?? 0.2) * 100
            return (
              <g key={ann.id}>
                <rect
                  x={x}
                  y={y}
                  width={w}
                  height={h}
                  rx="0.8"
                  fill="none"
                  stroke={color}
                  strokeWidth="0.6"
                  strokeDasharray={ann.type === 'zoom_panel' ? '2 1' : undefined}
                />
              </g>
            )
          }

          if (ann.type === 'outline' && t.points && t.points.length >= 3) {
            const pts = t.points.map((p) => `${p.x * 100},${p.y * 100}`).join(' ')
            return (
              <polygon
                key={ann.id}
                points={pts}
                fill={`${color}22`}
                stroke={color}
                strokeWidth="0.6"
              />
            )
          }

          if (ann.type === 'arrow') {
            const tx = t.x * 100
            const ty = t.y * 100
            const sx = tx > 50 ? tx - 14 : tx + 14
            const sy = ty > 50 ? ty - 14 : ty + 14
            return (
              <g key={ann.id}>
                <circle cx={tx} cy={ty} r="1.4" fill={color} opacity="0.9" />
                <line
                  x1={sx}
                  y1={sy}
                  x2={tx}
                  y2={ty}
                  stroke={color}
                  strokeWidth="0.7"
                  markerEnd={`url(#${maskId}-arrow)`}
                />
              </g>
            )
          }

          return (
            <circle
              key={ann.id}
              cx={t.x * 100}
              cy={t.y * 100}
              r="1.3"
              fill={color}
            />
          )
        })}

        {/* Live authoring drag preview */}
        {authoringMode && dragStart && dragCurrent && (
          <rect
            x={Math.min(dragStart.x, dragCurrent.x) * 100}
            y={Math.min(dragStart.y, dragCurrent.y) * 100}
            width={Math.abs(dragCurrent.x - dragStart.x) * 100}
            height={Math.abs(dragCurrent.y - dragStart.y) * 100}
            fill="rgba(56, 189, 248, 0.15)"
            stroke="#38bdf8"
            strokeWidth="0.5"
            strokeDasharray="1.5 1"
          />
        )}
      </svg>

      {/* Crisp HTML Label Pills for Spatial Overlays */}
      {spatialAnnotations.map((ann) => {
        const t = ann.target!
        const leftPct = Math.min(82, Math.max(2, t.x * 100))
        const topPct = Math.min(88, Math.max(4, t.y * 100))
        return (
          <div
            key={`lbl-${ann.id}`}
            style={{ left: `${leftPct}%`, top: `${topPct}%` }}
            className="absolute -translate-y-full rounded border border-slate-700 bg-slate-950/90 px-2 py-0.5 text-[11px] text-white shadow"
          >
            <span className="font-semibold">{ann.label}</span>
            <span className="ml-1.5 font-mono text-[9px] text-cyan-300">
              {(ann.confidence * 100).toFixed(0)}% • {ann.source}
            </span>
          </div>
        )
      })}

      {/* Live Zoomed-in Crop Panel */}
      {zoomTarget && (
        <div className="absolute top-3 right-3 z-20">
          <ZoomMagnifierPanel
            videoElement={videoElement}
            annotation={zoomTarget}
            currentTime={currentTime}
          />
        </div>
      )}

      {/* Non-spatial Uncertainty / Educational Callout Panels */}
      {calloutAnnotations.length > 0 && (
        <div className="absolute bottom-3 left-3 z-20 max-w-md space-y-1.5">
          {calloutAnnotations.map((ann) => (
            <div
              key={ann.id}
              className="rounded-lg border border-amber-400/50 bg-slate-950/90 px-3 py-2 text-xs text-amber-100 shadow-lg backdrop-blur"
            >
              <div className="flex items-center gap-1.5 font-semibold text-amber-300">
                <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                <span>{ann.label}</span>
              </div>
              {ann.explanation && (
                <p className="mt-1 text-[11px] leading-snug text-slate-200">
                  {ann.explanation}
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      {authoringMode && (
        <div className="absolute top-3 left-3 rounded bg-cyan-500/90 px-2.5 py-1 text-[11px] font-semibold text-slate-950 shadow">
          Click or drag on video to capture normalized coordinates
        </div>
      )}
    </div>
  )
}
