import axios from 'axios'
import type {
  AnnotationCreatePayload,
  AnnotationListResponse,
  ExtractedFrameListResponse,
  HealthStatus,
  LessonOverview,
  PhaseAnalysisResponse,
  PhaseModelsOverview,
  StudentQuestionResponse,
  SurgicalEvent,
  SurgicalEventListResponse,
  VideoAnnotation,
  VideoLesson,
  VideoListResponse,
  VideoMetadataUpdate,
  VideoProcessResponse,
} from '../types/video'
import type { EntitlementStatus } from '../types/licensing'
import type {
  CurriculumStageDetail,
  SimulationEvent,
  SimulationFrameIngestResponse,
  SimulationNarrationSegment,
  SimulationQuestionResponse,
  SimulationRecordingUploadResponse,
  SimulationSession,
  SimulationSessionDetail,
  SimulationStatusOverview,
  VideoSimulationSync,
} from '../types/simulation'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? ''

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
})

export function resolveMediaUrl(streamPath: string): string {
  if (!API_BASE_URL) {
    return streamPath
  }
  return `${API_BASE_URL.replace(/\/$/, '')}${streamPath}`
}

export async function fetchHealth(): Promise<HealthStatus> {
  const { data } = await apiClient.get<HealthStatus>('/api/v1/health')
  return data
}

export async function fetchVideos(): Promise<VideoListResponse> {
  const { data } = await apiClient.get<VideoListResponse>('/api/v1/videos')
  return data
}

export async function fetchVideo(videoId: string): Promise<VideoLesson> {
  const { data } = await apiClient.get<VideoLesson>(`/api/v1/videos/${videoId}`)
  return data
}

export async function uploadVideo(
  params: {
    file: File
    title?: string
    procedureType?: string
    description?: string
  },
  onProgress?: (percent: number) => void,
): Promise<VideoLesson> {
  const formData = new FormData()
  formData.append('file', params.file)
  if (params.title?.trim()) {
    formData.append('title', params.title.trim())
  }
  if (params.procedureType?.trim()) {
    formData.append('procedure_type', params.procedureType.trim())
  }
  if (params.description?.trim()) {
    formData.append('description', params.description.trim())
  }

  const { data } = await apiClient.post<VideoLesson>('/api/v1/videos/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 0,
    onUploadProgress: (event) => {
      if (event.total && onProgress) {
        onProgress(Math.round((event.loaded * 100) / event.total))
      }
    },
  })
  return data
}

export async function updateVideoMetadata(
  videoId: string,
  payload: VideoMetadataUpdate,
): Promise<VideoLesson> {
  const { data } = await apiClient.patch<VideoLesson>(
    `/api/v1/videos/${videoId}/metadata`,
    payload,
  )
  return data
}

export async function deleteVideo(videoId: string): Promise<void> {
  await apiClient.delete(`/api/v1/videos/${videoId}`)
}

export async function processVideo(
  videoId: string,
  params?: { interval_seconds?: number; max_frames?: number },
): Promise<VideoProcessResponse> {
  const { data } = await apiClient.post<VideoProcessResponse>(
    `/api/v1/videos/${videoId}/process`,
    params ?? {},
    { timeout: 120000 },
  )
  return data
}

export async function fetchFrames(
  videoId: string,
): Promise<ExtractedFrameListResponse> {
  const { data } = await apiClient.get<ExtractedFrameListResponse>(
    `/api/v1/videos/${videoId}/frames`,
  )
  return data
}

export async function fetchEvents(
  videoId: string,
): Promise<SurgicalEventListResponse> {
  const { data } = await apiClient.get<SurgicalEventListResponse>(
    `/api/v1/videos/${videoId}/events`,
  )
  return data
}

export async function createEvent(
  videoId: string,
  payload: { timestamp: number; title?: string; note: string; event_type?: string },
): Promise<SurgicalEvent> {
  const { data } = await apiClient.post<SurgicalEvent>(
    `/api/v1/videos/${videoId}/events`,
    payload,
  )
  return data
}

export async function deleteEvent(videoId: string, eventId: string): Promise<void> {
  await apiClient.delete(`/api/v1/videos/${videoId}/events/${eventId}`)
}

export async function fetchPhaseModels(): Promise<PhaseModelsOverview> {
  const { data } = await apiClient.get<PhaseModelsOverview>('/api/v1/phases/models')
  return data
}

export async function analyzeVideoPhases(
  videoId: string,
): Promise<PhaseAnalysisResponse> {
  const { data } = await apiClient.post<PhaseAnalysisResponse>(
    `/api/v1/videos/${videoId}/analyze-phases`,
    {},
    { timeout: 120000 },
  )
  return data
}

export async function importVerifiedPhases(
  videoId: string,
  segments: Array<{
    phase_label: string
    start_timestamp: number
    end_timestamp: number
    source?: string
    note?: string
  }>,
): Promise<PhaseAnalysisResponse> {
  const { data } = await apiClient.post<PhaseAnalysisResponse>(
    `/api/v1/videos/${videoId}/phases/import`,
    { segments, replace_existing: true },
  )
  return data
}

export async function fetchLesson(videoId: string): Promise<LessonOverview> {
  const { data } = await apiClient.get<LessonOverview>(
    `/api/v1/videos/${videoId}/lesson`,
  )
  return data
}

export async function generateLesson(
  videoId: string,
  options?: { synthesize_audio?: boolean; use_ollama?: boolean },
): Promise<LessonOverview> {
  const { data } = await apiClient.post<LessonOverview>(
    `/api/v1/videos/${videoId}/lesson/generate`,
    options ?? { synthesize_audio: true, use_ollama: true },
    { timeout: 180000 },
  )
  return data
}

export async function askInstructor(
  videoId: string,
  payload: { question: string; timestamp: number; use_ollama?: boolean },
): Promise<StudentQuestionResponse> {
  const { data } = await apiClient.post<StudentQuestionResponse>(
    `/api/v1/videos/${videoId}/ask`,
    payload,
    { timeout: 60000 },
  )
  return data
}

export async function fetchAnnotations(
  videoId: string,
): Promise<AnnotationListResponse> {
  const { data } = await apiClient.get<AnnotationListResponse>(
    `/api/v1/videos/${videoId}/annotations`,
  )
  return data
}

export async function createAnnotation(
  videoId: string,
  payload: AnnotationCreatePayload,
): Promise<VideoAnnotation> {
  const { data } = await apiClient.post<VideoAnnotation>(
    `/api/v1/videos/${videoId}/annotations`,
    payload,
  )
  return data
}

export async function syncEducationalCallouts(
  videoId: string,
): Promise<AnnotationListResponse> {
  const { data } = await apiClient.post<AnnotationListResponse>(
    `/api/v1/videos/${videoId}/annotations/sync-callouts`,
  )
  return data
}

export async function deleteAnnotation(
  videoId: string,
  annotationId: string,
): Promise<void> {
  await apiClient.delete(`/api/v1/videos/${videoId}/annotations/${annotationId}`)
}

export async function fetchSimulationStatus(): Promise<SimulationStatusOverview> {
  const { data } = await apiClient.get<SimulationStatusOverview>('/api/v1/simulation/status')
  return data
}

export async function fetchSimulationSessions(): Promise<SimulationSession[]> {
  const { data } = await apiClient.get<SimulationSession[]>('/api/v1/simulation/sessions')
  return data
}

export async function fetchSimulationCurriculum(
  procedureType = 'laparoscopic_cholecystectomy',
): Promise<CurriculumStageDetail[]> {
  const { data } = await apiClient.get<CurriculumStageDetail[]>(
    '/api/v1/simulation/curriculum',
    { params: { procedure_type: procedureType } },
  )
  return data
}

export async function createSimulationSession(payload: {
  title: string
  procedure_type: string
  simulation_type: string
  camera_label?: string
  sampling_fps: number
  aruco_enabled: boolean
  notes?: string
}): Promise<SimulationSession> {
  const { data } = await apiClient.post<SimulationSession>(
    '/api/v1/simulation/sessions',
    payload,
  )
  return data
}

export async function fetchSimulationSessionDetail(
  sessionId: string,
): Promise<SimulationSessionDetail> {
  const { data } = await apiClient.get<SimulationSessionDetail>(
    `/api/v1/simulation/sessions/${sessionId}`,
  )
  return data
}

export async function transitionSimulationSession(
  sessionId: string,
  action: 'start' | 'pause' | 'resume' | 'stop',
): Promise<SimulationSession> {
  const { data } = await apiClient.post<SimulationSession>(
    `/api/v1/simulation/sessions/${sessionId}/${action}`,
  )
  return data
}

export async function ingestSimulationFrame(
  sessionId: string,
  blob: Blob,
  timestampSeconds: number,
  clientDroppedDelta: number,
): Promise<SimulationFrameIngestResponse> {
  const formData = new FormData()
  formData.append('file', blob, 'frame.jpg')
  formData.append('timestamp_seconds', String(timestampSeconds))
  formData.append('client_dropped_delta', String(clientDroppedDelta))
  const { data } = await apiClient.post<SimulationFrameIngestResponse>(
    `/api/v1/simulation/sessions/${sessionId}/frames`,
    formData,
    { timeout: 15000 },
  )
  return data
}

export async function createSimulationNarration(
  sessionId: string,
  payload: {
    curriculum_stage?: string
    start_timestamp: number
    end_timestamp?: number
    custom_text?: string
    synthesize_audio?: boolean
    teaching_mode?: string
  },
): Promise<SimulationNarrationSegment> {
  const { data } = await apiClient.post<SimulationNarrationSegment>(
    `/api/v1/simulation/sessions/${sessionId}/narration`,
    payload,
  )
  return data
}

export async function updateSimulationNarrationTimestamps(
  sessionId: string,
  segmentId: string,
  payload: { start_timestamp?: number; end_timestamp: number },
): Promise<SimulationNarrationSegment> {
  const { data } = await apiClient.patch<SimulationNarrationSegment>(
    `/api/v1/simulation/sessions/${sessionId}/narration/${segmentId}`,
    payload,
  )
  return data
}

export async function createSimulationNote(
  sessionId: string,
  payload: {
    timestamp: number
    title?: string
    note: string
    kind?: 'study_note' | 'bookmark'
  },
): Promise<SimulationEvent> {
  const { data } = await apiClient.post<SimulationEvent>(
    `/api/v1/simulation/sessions/${sessionId}/events`,
    payload,
  )
  return data
}

export async function askSimulationInstructor(
  sessionId: string,
  payload: { question: string; timestamp: number; use_ollama?: boolean },
): Promise<SimulationQuestionResponse> {
  const { data } = await apiClient.post<SimulationQuestionResponse>(
    `/api/v1/simulation/sessions/${sessionId}/ask`,
    payload,
  )
  return data
}

export async function uploadSimulationRecording(
  sessionId: string,
  blob: Blob,
  filename: string,
): Promise<SimulationRecordingUploadResponse> {
  const formData = new FormData()
  formData.append('file', blob, filename)
  const { data } = await apiClient.post<SimulationRecordingUploadResponse>(
    `/api/v1/simulation/sessions/${sessionId}/recording`,
    formData,
    { timeout: 180000 },
  )
  return data
}

export async function fetchVideoSimulationSync(
  videoId: string,
): Promise<VideoSimulationSync> {
  const { data } = await apiClient.get<VideoSimulationSync>(
    `/api/v1/videos/${videoId}/simulation-sync`,
  )
  return data
}

export async function deleteSimulationSession(sessionId: string): Promise<void> {
  await apiClient.delete(`/api/v1/simulation/sessions/${sessionId}`)
}

export async function fetchDashboardSummary(): Promise<import('../types/licensing').DashboardSummary> {
  const { data } = await apiClient.get<import('../types/licensing').DashboardSummary>(
    '/api/v1/dashboard/summary',
  )
  return data
}

export async function fetchLicensingStatus(): Promise<EntitlementStatus> {
  const { data } = await apiClient.get<EntitlementStatus>('/api/v1/licensing/status')
  return data
}

export async function startTrialAccess(): Promise<EntitlementStatus> {
  const { data } = await apiClient.post<EntitlementStatus>('/api/v1/licensing/trial/start')
  return data
}

export async function pauseTrialAccess(): Promise<EntitlementStatus> {
  const { data } = await apiClient.post<EntitlementStatus>('/api/v1/licensing/trial/pause')
  return data
}

export async function sendTrialHeartbeat(): Promise<EntitlementStatus> {
  const { data } = await apiClient.post<EntitlementStatus>(
    '/api/v1/licensing/trial/heartbeat',
    {},
  )
  return data
}

export async function activateLicenseKey(payload: {
  activation_key: string
  device_label?: string
}): Promise<EntitlementStatus> {
  const { data } = await apiClient.post<EntitlementStatus>(
    '/api/v1/licensing/activate',
    payload,
  )
  return data
}

export async function deactivateLicenseKey(): Promise<EntitlementStatus> {
  const { data } = await apiClient.post<EntitlementStatus>(
    '/api/v1/licensing/deactivate',
    {},
  )
  return data
}

export function formatTrialHoursMinutes(seconds: number | null | undefined): string {
  if (seconds == null || !Number.isFinite(seconds) || seconds <= 0) {
    return '0h 00m'
  }
  const totalMinutes = Math.floor(seconds / 60)
  const hrs = Math.floor(totalMinutes / 60)
  const mins = totalMinutes % 60
  return `${hrs}h ${String(mins).padStart(2, '0')}m`
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null || !Number.isFinite(seconds) || seconds < 0) {
    return '--:--'
  }
  const totalSec = Math.floor(seconds)
  const hrs = Math.floor(totalSec / 3600)
  const mins = Math.floor((totalSec % 3600) / 60)
  const secs = totalSec % 60
  if (hrs > 0) {
    return `${hrs}:${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
  }
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  const kb = bytes / 1024
  if (kb < 1024) return `${kb.toFixed(1)} KB`
  const mb = kb / 1024
  if (mb < 1024) return `${mb.toFixed(1)} MB`
  return `${(mb / 1024).toFixed(2)} GB`
}
