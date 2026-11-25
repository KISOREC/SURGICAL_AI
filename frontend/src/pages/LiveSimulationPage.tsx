import { useCallback, useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  AlertTriangle,
  Camera,
  CameraOff,
  CheckCircle2,
  CircleDot,
  Clock,
  Film,
  Pause,
  Play,
  PlayCircle,
  RefreshCw,
  ShieldAlert,
  Square,
  Trash2,
  Video as VideoIcon,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import {
  createSimulationSession,
  deleteSimulationSession,
  fetchSimulationSessionDetail,
  fetchSimulationSessions,
  fetchSimulationStatus,
  formatDuration,
  ingestSimulationFrame,
  resolveMediaUrl,
  transitionSimulationSession,
  uploadSimulationRecording,
} from '../lib/api'
import { SimulationInstructorPanel } from '../simulation/SimulationInstructorPanel'
import type { ArucoMarker2D, SimulationFrameIngestResponse } from '../types/simulation'

type CameraState =
  | 'idle'
  | 'requesting_permission'
  | 'active'
  | 'permission_denied'
  | 'device_unavailable'
  | 'disconnected'

export function LiveSimulationPage() {
  const queryClient = useQueryClient()
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const captureCanvasRef = useRef<HTMLCanvasElement | null>(null)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const recordedChunksRef = useRef<Blob[]>([])
  const inFlightRef = useRef(false)
  const pendingDroppedRef = useRef(0)

  const [cameraState, setCameraState] = useState<CameraState>('idle')
  const [cameraError, setCameraError] = useState<string | null>(null)
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([])
  const [selectedDeviceId, setSelectedDeviceId] = useState<string>('')
  const [activeCameraLabel, setActiveCameraLabel] = useState<string>('')

  const [sessionTitle, setSessionTitle] = useState('Laparoscopic Box Simulator Practice')
  const [procedureType, setProcedureType] = useState('laparoscopic_cholecystectomy')
  const [samplingFps, setSamplingFps] = useState(1.5)
  const [arucoEnabled, setArucoEnabled] = useState(false)
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null)
  const [displayElapsed, setDisplayElapsed] = useState(0)

  const [latestMarkers, setLatestMarkers] = useState<ArucoMarker2D[]>([])
  const [failedFrames, setFailedFrames] = useState<Record<string, boolean>>({})

  const [recordingConsent, setRecordingConsent] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [recordingError, setRecordingError] = useState<string | null>(null)
  const [savedLessonUrl, setSavedLessonUrl] = useState<string | null>(null)

  const mediaRecorderSupported =
    typeof window !== 'undefined' && typeof MediaRecorder !== 'undefined'

  const { data: simStatus } = useQuery({
    queryKey: ['sim-status'],
    queryFn: fetchSimulationStatus,
  })

  const { data: sessions } = useQuery({
    queryKey: ['sim-sessions'],
    queryFn: fetchSimulationSessions,
  })

  const { data: sessionDetail } = useQuery({
    queryKey: ['sim-detail', activeSessionId],
    queryFn: () => fetchSimulationSessionDetail(activeSessionId!),
    enabled: Boolean(activeSessionId),
  })

  const currentSession = sessionDetail?.session ?? null

  const refreshDevices = useCallback(async () => {
    if (!navigator.mediaDevices?.enumerateDevices) return
    try {
      const list = await navigator.mediaDevices.enumerateDevices()
      const videoInputs = list.filter((d) => d.kind === 'videoinput')
      setDevices(videoInputs)
      if (!selectedDeviceId && videoInputs.length > 0) {
        setSelectedDeviceId(videoInputs[0].deviceId)
      }
    } catch {
      // Ignore enumerate failure prior to permission
    }
  }, [selectedDeviceId])

  const stopCamera = useCallback(() => {
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      recorderRef.current.stop()
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null
    }
    setIsRecording(false)
    setActiveCameraLabel('')
    setCameraState('idle')
  }, [])

  const startCamera = async (deviceIdOverride?: string) => {
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraState('device_unavailable')
      setCameraError('Browser MediaDevices API is unavailable in this context.')
      return
    }
    stopCamera()
    setCameraError(null)
    setCameraState('requesting_permission')

    try {
      const targetId = deviceIdOverride ?? selectedDeviceId
      const constraints: MediaStreamConstraints = {
        video: targetId
          ? { deviceId: { exact: targetId }, width: { ideal: 1280 }, height: { ideal: 720 } }
          : { width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      }
      const stream = await navigator.mediaDevices.getUserMedia(constraints)
      streamRef.current = stream
      const videoTrack = stream.getVideoTracks()[0]
      if (videoTrack) {
        setActiveCameraLabel(videoTrack.label || 'Connected Camera')
        videoTrack.onended = () => {
          streamRef.current = null
          setIsRecording(false)
          setCameraState('disconnected')
          setCameraError('Camera stream disconnected unexpectedly.')
        }
      }
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        void videoRef.current.play()
      }
      setCameraState('active')
      await refreshDevices()
    } catch (err: unknown) {
      const name = err instanceof DOMException ? err.name : ''
      if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
        setCameraState('permission_denied')
        setCameraError(
          'Camera permission denied. Allow webcam access in browser settings and retry.',
        )
      } else if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
        setCameraState('device_unavailable')
        setCameraError('No webcam or laparoscopic simulator camera was found.')
      } else {
        setCameraState('device_unavailable')
        setCameraError(
          err instanceof Error ? err.message : 'Unable to open camera device.',
        )
      }
    }
  }

  useEffect(() => {
    void refreshDevices()
    const handler = () => void refreshDevices()
    navigator.mediaDevices?.addEventListener?.('devicechange', handler)
    return () => {
      navigator.mediaDevices?.removeEventListener?.('devicechange', handler)
      stopCamera()
    }
  }, [refreshDevices, stopCamera])

  // Keep elapsed timer ticking smoothly while session is active
  useEffect(() => {
    if (!currentSession) {
      setDisplayElapsed(0)
      return
    }
    setDisplayElapsed(currentSession.elapsed_seconds)
    if (currentSession.status !== 'active') return
    const t0 = performance.now()
    const base = currentSession.elapsed_seconds
    const timer = window.setInterval(() => {
      setDisplayElapsed(base + (performance.now() - t0) / 1000)
    }, 250)
    return () => window.clearInterval(timer)
  }, [currentSession?.id, currentSession?.status, currentSession?.elapsed_seconds])

  const createSessionMutation = useMutation({
    mutationFn: () =>
      createSimulationSession({
        title: sessionTitle,
        procedure_type: procedureType,
        camera_label: activeCameraLabel || undefined,
        sampling_fps: samplingFps,
        aruco_enabled: arucoEnabled,
      }),
    onSuccess: (created) => {
      setActiveSessionId(created.id)
      setSavedLessonUrl(null)
      setLatestMarkers([])
      void queryClient.invalidateQueries({ queryKey: ['sim-sessions'] })
      void queryClient.invalidateQueries({ queryKey: ['sim-detail', created.id] })
    },
  })

  const lifecycleMutation = useMutation({
    mutationFn: ({
      id,
      action,
    }: {
      id: string
      action: 'start' | 'pause' | 'resume' | 'stop'
    }) => transitionSimulationSession(id, action),
    onSuccess: (updated) => {
      void queryClient.invalidateQueries({ queryKey: ['sim-sessions'] })
      void queryClient.invalidateQueries({ queryKey: ['sim-detail', updated.id] })
    },
  })

  const deleteSessionMutation = useMutation({
    mutationFn: deleteSimulationSession,
    onSuccess: (_res, deletedId) => {
      if (activeSessionId === deletedId) {
        setActiveSessionId(null)
      }
      void queryClient.invalidateQueries({ queryKey: ['sim-sessions'] })
    },
  })

  const recordingUploadMutation = useMutation({
    mutationFn: ({
      sessionId,
      blob,
      filename,
    }: {
      sessionId: string
      blob: Blob
      filename: string
    }) => uploadSimulationRecording(sessionId, blob, filename),
    onSuccess: (res) => {
      setSavedLessonUrl(res.lesson_url)
      void queryClient.invalidateQueries({ queryKey: ['videos'] })
      void queryClient.invalidateQueries({ queryKey: ['sim-sessions'] })
      void queryClient.invalidateQueries({ queryKey: ['sim-detail', res.session.id] })
    },
    onError: (err: unknown) => {
      setRecordingError(
        err instanceof Error ? err.message : 'Failed to save simulation recording.',
      )
    },
  })

  // Decoupled low-FPS frame sampler: NEVER blocks <video> preview
  useEffect(() => {
    if (
      cameraState !== 'active' ||
      !currentSession ||
      currentSession.status !== 'active'
    ) {
      return
    }

    const intervalMs = Math.max(200, Math.round(1000 / currentSession.sampling_fps))
    const timer = window.setInterval(() => {
      const videoEl = videoRef.current
      if (!videoEl || videoEl.readyState < 2 || videoEl.videoWidth === 0) return

      if (inFlightRef.current) {
        // Non-blocking drop policy: count dropped frames instead of queuing
        pendingDroppedRef.current += 1
        return
      }

      if (!captureCanvasRef.current) {
        captureCanvasRef.current = document.createElement('canvas')
      }
      const canvas = captureCanvasRef.current
      canvas.width = videoEl.videoWidth
      canvas.height = videoEl.videoHeight
      const ctx = canvas.getContext('2d')
      if (!ctx) return
      ctx.drawImage(videoEl, 0, 0, canvas.width, canvas.height)

      const droppedToReport = pendingDroppedRef.current
      pendingDroppedRef.current = 0
      const captureTs = Number(displayElapsed.toFixed(2))

      inFlightRef.current = true
      canvas.toBlob(
        async (blob) => {
          if (!blob) {
            inFlightRef.current = false
            return
          }
          try {
            const res: SimulationFrameIngestResponse = await ingestSimulationFrame(
              currentSession.id,
              blob,
              captureTs,
              droppedToReport,
            )
            if (res.frame) {
              setLatestMarkers(res.frame.aruco_markers)
            }
            void queryClient.invalidateQueries({
              queryKey: ['sim-detail', currentSession.id],
            })
          } catch {
            // Keep preview running smoothly even if a frame upload fails
          } finally {
            inFlightRef.current = false
          }
        },
        'image/jpeg',
        0.82,
      )
    }, intervalMs)

    return () => window.clearInterval(timer)
  }, [cameraState, currentSession, displayElapsed, queryClient])

  const startRecording = () => {
    setRecordingError(null)
    if (!mediaRecorderSupported) {
      setRecordingError('MediaRecorder is not supported in this browser.')
      return
    }
    if (!recordingConsent) {
      setRecordingError(
        'Please confirm local-only recording permission before starting recording.',
      )
      return
    }
    if (!streamRef.current || !activeSessionId) {
      setRecordingError('Connect the camera and create a simulation session first.')
      return
    }

    const candidates = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm', 'video/mp4']
    const mimeType = candidates.find((m) => MediaRecorder.isTypeSupported(m))
    if (!mimeType) {
      setRecordingError('No supported MediaRecorder video codec found in this browser.')
      return
    }

    try {
      recordedChunksRef.current = []
      const recorder = new MediaRecorder(streamRef.current, { mimeType })
      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) {
          recordedChunksRef.current.push(e.data)
        }
      }
      recorder.onstop = () => {
        setIsRecording(false)
        const blob = new Blob(recordedChunksRef.current, { type: mimeType })
        if (blob.size > 0 && activeSessionId) {
          const ext = mimeType.includes('mp4') ? 'mp4' : 'webm'
          recordingUploadMutation.mutate({
            sessionId: activeSessionId,
            blob,
            filename: `simulation_${activeSessionId.slice(0, 8)}.${ext}`,
          })
        }
      }
      recorder.start(1000)
      recorderRef.current = recorder
      setIsRecording(true)
    } catch (err: unknown) {
      setRecordingError(
        err instanceof Error ? err.message : 'Unable to start browser recording.',
      )
    }
  }

  const stopRecording = () => {
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      recorderRef.current.stop()
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Experimental Live Simulation Studio
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Connect a webcam or laparoscopic box simulator locally. Camera preview stays
            independent from low-FPS analysis and never transmits externally by default.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-medium ${
              cameraState === 'active'
                ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                : cameraState === 'permission_denied' || cameraState === 'disconnected'
                  ? 'border-rose-500/40 bg-rose-500/15 text-rose-300'
                  : 'border-slate-700 bg-slate-900 text-slate-300'
            }`}
          >
            {cameraState === 'active' ? (
              <Camera className="h-3.5 w-3.5" />
            ) : (
              <CameraOff className="h-3.5 w-3.5" />
            )}
            Camera: {cameraState.replace(/_/g, ' ')}
          </span>

          {isRecording && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/50 bg-rose-500/20 px-3 py-1 font-semibold text-rose-200">
              <CircleDot className="h-3.5 w-3.5 animate-pulse" />
              RECORDING LOCALLY
            </span>
          )}
        </div>
      </div>

      {simStatus && !simStatus.instrument_adapter.ready && (
        <div className="flex items-start gap-2 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            <p className="font-semibold">
              Experimental Simulation Mode — Instrument Detector Checkpoint Required
            </p>
            <p className="mt-0.5 text-amber-200/80">
              {simStatus.instrument_adapter.reason} This module never assesses clinical
              competency or surgical safety.
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          {/* Camera Controls */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900 p-3 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={selectedDeviceId}
                onChange={(e) => {
                  setSelectedDeviceId(e.target.value)
                  if (cameraState === 'active') {
                    void startCamera(e.target.value)
                  }
                }}
                aria-label="Select camera device"
                className="max-w-xs rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
              >
                {devices.length === 0 ? (
                  <option value="">Default Camera Device</option>
                ) : (
                  devices.map((dev, idx) => (
                    <option key={dev.deviceId || idx} value={dev.deviceId}>
                      {dev.label || `Camera ${idx + 1}`}
                    </option>
                  ))
                )}
              </select>

              <button
                type="button"
                onClick={() => void refreshDevices()}
                title="Refresh camera list"
                className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800"
              >
                <RefreshCw className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="flex items-center gap-2">
              {cameraState !== 'active' ? (
                <button
                  type="button"
                  onClick={() => void startCamera()}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-cyan-400"
                >
                  <Camera className="h-3.5 w-3.5" />
                  Start Camera
                </button>
              ) : (
                <button
                  type="button"
                  onClick={stopCamera}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-rose-500 px-3 py-1.5 font-semibold text-white hover:bg-rose-400"
                >
                  <CameraOff className="h-3.5 w-3.5" />
                  Stop Camera Immediately
                </button>
              )}
            </div>
          </div>

          {/* Live Camera Preview + 2D ArUco Overlay */}
          <div className="relative aspect-video overflow-hidden rounded-xl border border-slate-800 bg-black">
            <video
              ref={videoRef}
              autoPlay
              muted
              playsInline
              className="h-full w-full object-contain"
            />

            {/* Optional 2D ArUco Overlay */}
            {cameraState === 'active' && arucoEnabled && latestMarkers.length > 0 && (
              <svg
                viewBox="0 0 100 100"
                preserveAspectRatio="none"
                className="pointer-events-none absolute inset-0 h-full w-full"
              >
                {latestMarkers.map((m) => (
                  <g key={m.marker_id}>
                    <polygon
                      points={m.corners_normalized
                        .map((c) => `${c.x * 100},${c.y * 100}`)
                        .join(' ')}
                      fill="rgba(52, 211, 153, 0.15)"
                      stroke="#34d399"
                      strokeWidth="0.6"
                    />
                    <text
                      x={m.center_normalized.x * 100}
                      y={m.center_normalized.y * 100}
                      fill="#34d399"
                      fontSize="3.2"
                      fontWeight="bold"
                    >
                      ArUco #{m.marker_id} (2D)
                    </text>
                  </g>
                ))}
              </svg>
            )}

            {cameraState !== 'active' && (
              <div className="absolute inset-0 flex flex-col items-center justify-center bg-slate-950/90 p-6 text-center">
                <CameraOff className="h-10 w-10 text-slate-500" />
                <p className="mt-3 text-sm font-semibold text-white">
                  {cameraState === 'permission_denied'
                    ? 'Camera Permission Denied'
                    : cameraState === 'device_unavailable'
                      ? 'Camera Device Unavailable'
                      : cameraState === 'disconnected'
                        ? 'Camera Disconnected'
                        : cameraState === 'requesting_permission'
                          ? 'Requesting Browser Camera Permission...'
                          : 'Camera Preview Inactive'}
                </p>
                <p className="mt-1 max-w-md text-xs text-slate-400">
                  {cameraError ||
                    'Click "Start Camera" to grant local browser webcam access for simulation practice.'}
                </p>
              </div>
            )}
          </div>

          {/* Session Management & Recording Controls */}
          <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <VideoIcon className="h-4 w-4 text-cyan-400" />
                Simulation Session Controls
              </h2>
              {currentSession && (
                <div className="flex items-center gap-2">
                  <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] uppercase text-cyan-300">
                    {currentSession.status}
                  </span>
                  <span className="inline-flex items-center gap-1 font-mono text-slate-200">
                    <Clock className="h-3.5 w-3.5 text-cyan-400" />
                    {formatDuration(displayElapsed)}
                  </span>
                </div>
              )}
            </div>

            <div className="grid gap-3 sm:grid-cols-4">
              <input
                type="text"
                value={sessionTitle}
                onChange={(e) => setSessionTitle(e.target.value)}
                placeholder="Session title"
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white sm:col-span-2"
              />
              <select
                value={procedureType}
                onChange={(e) => setProcedureType(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
              >
                <option value="laparoscopic_cholecystectomy">
                  Laparoscopic Cholecystectomy
                </option>
                <option value="laparoscopic_simulation">
                  Laparoscopic Simulation
                </option>
              </select>
              <select
                value={samplingFps}
                onChange={(e) => setSamplingFps(Number(e.target.value))}
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
                title="Frame sampling rate"
              >
                <option value={1}>Sample 1 FPS</option>
                <option value={1.5}>Sample 1.5 FPS</option>
                <option value={2}>Sample 2 FPS</option>
                <option value={3}>Sample 3 FPS</option>
              </select>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <label className="flex cursor-pointer items-center gap-2 text-slate-300">
                <input
                  type="checkbox"
                  checked={arucoEnabled}
                  onChange={(e) => setArucoEnabled(e.target.checked)}
                  className="accent-cyan-400"
                />
                Enable experimental 2D OpenCV ArUco marker detection (DICT_4X4_50)
              </label>

              <button
                type="button"
                onClick={() => createSessionMutation.mutate()}
                disabled={createSessionMutation.isPending}
                className="rounded-lg bg-cyan-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-cyan-400"
              >
                {createSessionMutation.isPending ? 'Creating...' : 'New Session'}
              </button>
            </div>

            {currentSession && (
              <div className="space-y-3 border-t border-slate-800 pt-3">
                <div className="flex flex-wrap items-center gap-2">
                  {(currentSession.status === 'created' ||
                    currentSession.status === 'paused') && (
                    <button
                      type="button"
                      onClick={() =>
                        lifecycleMutation.mutate({
                          id: currentSession.id,
                          action:
                            currentSession.status === 'created' ? 'start' : 'resume',
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-emerald-400"
                    >
                      <Play className="h-3.5 w-3.5" />
                      {currentSession.status === 'created' ? 'Start Session' : 'Resume'}
                    </button>
                  )}

                  {currentSession.status === 'active' && (
                    <button
                      type="button"
                      onClick={() =>
                        lifecycleMutation.mutate({
                          id: currentSession.id,
                          action: 'pause',
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-amber-400 px-3 py-1.5 font-semibold text-slate-950 hover:bg-amber-300"
                    >
                      <Pause className="h-3.5 w-3.5" />
                      Pause
                    </button>
                  )}

                  {currentSession.status !== 'completed' && (
                    <button
                      type="button"
                      onClick={() =>
                        lifecycleMutation.mutate({
                          id: currentSession.id,
                          action: 'stop',
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-500/50 bg-rose-500/15 px-3 py-1.5 font-semibold text-rose-200 hover:bg-rose-500/25"
                    >
                      <Square className="h-3.5 w-3.5" />
                      Stop &amp; Finalize
                    </button>
                  )}
                </div>

                {/* Pipeline Telemetry */}
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  <div className="rounded-lg border border-slate-800 bg-slate-950 p-2">
                    <p className="text-[10px] text-slate-400">Processed Frames</p>
                    <p className="font-mono text-sm font-semibold text-white">
                      {currentSession.frames_processed_count}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-800 bg-slate-950 p-2">
                    <p className="text-[10px] text-slate-400">Dropped (Backpressure)</p>
                    <p className="font-mono text-sm font-semibold text-amber-300">
                      {currentSession.frames_dropped_count}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-800 bg-slate-950 p-2">
                    <p className="text-[10px] text-slate-400">Last Frame Latency</p>
                    <p className="font-mono text-sm font-semibold text-cyan-300">
                      {currentSession.last_processing_ms != null
                        ? `${currentSession.last_processing_ms} ms`
                        : '--'}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-800 bg-slate-950 p-2">
                    <p className="text-[10px] text-slate-400">ArUco Markers (2D)</p>
                    <p className="font-mono text-sm font-semibold text-emerald-300">
                      {latestMarkers.length}
                    </p>
                  </div>
                </div>

                {/* Optional Local Recording */}
                <div className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <label className="flex cursor-pointer items-center gap-2 text-[11px] text-slate-300">
                      <input
                        type="checkbox"
                        checked={recordingConsent}
                        onChange={(e) => setRecordingConsent(e.target.checked)}
                        className="accent-rose-400"
                      />
                      I consent to local recording (educational simulation only, no patient video)
                    </label>

                    <div className="flex items-center gap-2">
                      {!isRecording ? (
                        <button
                          type="button"
                          onClick={startRecording}
                          disabled={
                            cameraState !== 'active' ||
                            !recordingConsent ||
                            !mediaRecorderSupported
                          }
                          className="inline-flex items-center gap-1 rounded bg-rose-500 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-rose-400 disabled:opacity-40"
                        >
                          <CircleDot className="h-3 w-3" />
                          Start Recording
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={stopRecording}
                          className="inline-flex items-center gap-1 rounded bg-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-white"
                        >
                          <Square className="h-3 w-3" />
                          Stop &amp; Save Recording
                        </button>
                      )}
                    </div>
                  </div>

                  {recordingUploadMutation.isPending && (
                    <p className="text-[11px] text-cyan-300">
                      Saving &amp; processing simulation recording into Lesson Library...
                    </p>
                  )}

                  {recordingError && (
                    <p className="flex items-center gap-1 text-[11px] text-rose-300">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      {recordingError}
                    </p>
                  )}

                  {(savedLessonUrl || currentSession.recorded_video_id) && (
                    <Link
                      to={
                        savedLessonUrl || `/lessons/${currentSession.recorded_video_id}`
                      }
                      className="inline-flex items-center gap-1.5 rounded bg-emerald-500/15 px-2.5 py-1 text-[11px] font-semibold text-emerald-300 hover:bg-emerald-500/25"
                    >
                      <PlayCircle className="h-3.5 w-3.5" />
                      Open Saved Simulation Recording in Lesson Workspace
                    </Link>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Captured Frame Strip */}
          {sessionDetail && sessionDetail.recent_frames.length > 0 && (
            <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900 p-4">
              <h3 className="flex items-center gap-1.5 text-xs font-semibold text-white">
                <Film className="h-3.5 w-3.5 text-cyan-400" />
                Recent Sampled Simulation Frames ({sessionDetail.recent_frames.length})
              </h3>
              <div className="flex gap-2 overflow-x-auto pb-1">
                {sessionDetail.recent_frames.map((frame) => (
                  <div
                    key={frame.id}
                    className="shrink-0 overflow-hidden rounded-lg border border-slate-800 bg-slate-950"
                  >
                    {failedFrames[frame.id] ? (
                      <div className="flex h-16 w-28 items-center justify-center text-[10px] text-slate-500">
                        Unavailable
                      </div>
                    ) : (
                      <img
                        src={resolveMediaUrl(frame.image_url)}
                        alt={`Sim frame ${frame.frame_index}`}
                        onError={() =>
                          setFailedFrames((prev) => ({ ...prev, [frame.id]: true }))
                        }
                        className="h-16 w-28 object-cover"
                      />
                    )}
                    <div className="px-2 py-0.5 font-mono text-[10px] text-slate-300">
                      #{frame.frame_index} • {frame.timestamp_seconds.toFixed(1)}s
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Persistent Past Sessions */}
          {sessions && sessions.length > 0 && (
            <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs">
              <h3 className="font-semibold text-white">Saved Simulation Sessions</h3>
              <div className="space-y-1.5">
                {sessions.map((s) => (
                  <div
                    key={s.id}
                    className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border p-2.5 ${
                      s.id === activeSessionId
                        ? 'border-cyan-500/50 bg-cyan-500/10'
                        : 'border-slate-800 bg-slate-950/60'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => setActiveSessionId(s.id)}
                      className="text-left"
                    >
                      <p className="font-medium text-white">{s.title}</p>
                      <p className="text-[11px] text-slate-400">
                        {s.status} • {formatDuration(s.elapsed_seconds)} •{' '}
                        {s.frames_processed_count} frames
                      </p>
                    </button>
                    <div className="flex items-center gap-2">
                      {s.recorded_video_id && (
                        <Link
                          to={`/lessons/${s.recorded_video_id}`}
                          className="inline-flex items-center gap-1 rounded bg-emerald-500/15 px-2 py-1 text-[11px] text-emerald-300 hover:bg-emerald-500/25"
                        >
                          <CheckCircle2 className="h-3 w-3" />
                          Replay
                        </Link>
                      )}
                      <button
                        type="button"
                        onClick={() => deleteSessionMutation.mutate(s.id)}
                        title="Delete simulation session"
                        className="rounded p-1 text-slate-500 hover:text-rose-400"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <aside>
          <SimulationInstructorPanel
            sessionId={activeSessionId}
            elapsedSeconds={displayElapsed}
            evidence={sessionDetail?.evidence_summary ?? null}
          />
        </aside>
      </div>
    </div>
  )
}
