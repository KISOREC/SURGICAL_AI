import axios from 'axios'
import type {
  HealthStatus,
  VideoLesson,
  VideoListResponse,
  VideoMetadataUpdate,
} from '../types/video'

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
