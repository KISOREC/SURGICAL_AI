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
