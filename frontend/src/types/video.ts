export interface HealthStatus {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  database_status: string;
  storage_writable: boolean;
  ffmpeg_available: boolean;
  educational_disclaimer: string;
}

export interface VideoLesson {
  id: string;
  title: string;
  procedure_type: string;
  description: string | null;
  source_type: string;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  duration_seconds: number | null;
  fps: number | null;
  width: number | null;
  height: number | null;
  codec: string | null;
  frame_count: number;
  thumbnail_url: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  stream_url: string;
}

export interface VideoListResponse {
  items: VideoLesson[];
  total: number;
}

export interface VideoMetadataUpdate {
  title?: string;
  procedure_type?: string;
  description?: string;
  duration_seconds?: number;
  fps?: number;
  width?: number;
  height?: number;
}

export interface ExtractedFrame {
  id: string;
  video_id: string;
  frame_index: number;
  timestamp_seconds: number;
  width: number | null;
  height: number | null;
  image_url: string;
  created_at: string;
}

export interface ExtractedFrameListResponse {
  items: ExtractedFrame[];
  total: number;
}

export interface SurgicalEvent {
  id: string;
  video_id: string;
  session_id: string;
  timestamp: number;
  duration_seconds: number | null;
  event_type: string;
  procedure: string;
  phase: { label: string; confidence: number | null } | null;
  observations: Array<Record<string, unknown>>;
  anatomy: Array<Record<string, unknown>>;
  instruments: Array<Record<string, unknown>>;
  annotations: Array<Record<string, unknown>>;
  educational_explanation: string | null;
  references: Array<Record<string, unknown>>;
  evidence: Record<string, unknown> | null;
  model_name: string;
  model_version: string;
  verification_status: string;
  created_at: string;
}

export interface SurgicalEventListResponse {
  items: SurgicalEvent[];
  total: number;
}

export interface VideoProcessResponse {
  video_id: string;
  status: string;
  duration_seconds: number | null;
  fps: number | null;
  width: number | null;
  height: number | null;
  codec: string | null;
  thumbnail_url: string | null;
  extracted_frames_count: number;
  events_created_count: number;
}
