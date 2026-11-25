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

export interface PhaseDefinition {
  id: string;
  index: number;
  display_name: string;
  cholec80_name: string;
  color: string;
  educational_summary: string;
}

export interface PhaseAdapterStatus {
  adapter_name: string;
  model_version: string;
  architecture: string;
  ready: boolean;
  status: string;
  reason: string;
  procedure_scope: string;
  supported_phases: string[];
}

export interface PhaseModelsOverview {
  adapters: PhaseAdapterStatus[];
  taxonomy: PhaseDefinition[];
}

export interface PhaseSegment {
  phase_label: string;
  display_name: string;
  start_timestamp: number;
  end_timestamp: number;
  duration_seconds: number;
  confidence: number | null;
  frame_count: number | null;
  uncertainty_flagged: boolean;
  verification_status: string;
}

export interface PhaseAnalysisResponse {
  video_id: string;
  model_status: string;
  model_name: string;
  model_version: string;
  device: string;
  latency_ms: number | null;
  message: string;
  segments: PhaseSegment[];
  events_created_count: number;
}

export interface KnowledgeReference {
  title: string;
  source_title: string;
  author: string;
  publication_or_edition: string;
  url_or_identifier: string;
  page_or_section: string;
  license: string;
  educator_review_status: string;
}

export interface NarrationSegment {
  id: string;
  video_id: string;
  order_index: number;
  segment_type: string;
  teaching_mode: string;
  is_video_timestamped: boolean;
  phase_id: string | null;
  timestamp: number;
  duration_seconds: number | null;
  title: string;
  script_text: string;
  recommended_pause: boolean;
  uncertainty_notice: string | null;
  audio_url: string | null;
  tts_engine: string | null;
  llm_provider: string;
  verification_status: string;
  references: KnowledgeReference[];
  created_at: string;
}

export interface SelfCheckQuestion {
  id: string;
  question: string;
  options: string[];
  correct_index: number;
  explanation: string;
  reference_slug: string;
}

export interface LessonOverview {
  video_id: string;
  procedure_type: string;
  teaching_mode: string;
  llm_provider: string;
  tts_engine: string | null;
  audio_generated_count: number;
  tts_error?: string | null;
  segments: NarrationSegment[];
  questions: SelfCheckQuestion[];
  references: KnowledgeReference[];
  educational_disclaimer: string;
}

export interface StudentQuestionResponse {
  video_id: string;
  timestamp: number;
  question: string;
  answer_summary: string;
  frame_extracted: string[];
  frame_inspected: string[];
  ai_predictions: string[];
  educator_verified: string[];
  established_medical_knowledge: string[];
  uncertain_or_unverified: string[];
  references: KnowledgeReference[];
  llm_provider: string;
  educational_disclaimer: string;
}

export type AnnotationType =
  | 'arrow'
  | 'label'
  | 'box'
  | 'outline'
  | 'zoom_panel'
  | 'callout';

export type AnnotationCategory =
  | 'anatomy'
  | 'instrument'
  | 'region'
  | 'safety_callout';

export type AnnotationSource =
  | 'cv_detection'
  | 'segmentation'
  | 'verified_annotation'
  | 'educator_callout';

export interface NormalizedPoint {
  x: number;
  y: number;
}

export interface AnnotationTarget {
  x: number;
  y: number;
  width?: number | null;
  height?: number | null;
  points?: NormalizedPoint[] | null;
}

export interface VideoAnnotation {
  id: string;
  video_id: string;
  timestamp: number;
  duration: number;
  type: AnnotationType;
  category: AnnotationCategory;
  target: AnnotationTarget | null;
  label: string;
  explanation: string | null;
  source: AnnotationSource;
  model_name: string | null;
  confidence: number;
  dim_background: boolean;
  zoom_factor: number;
  freeze_frame: boolean;
  created_at: string;
}

export interface AnnotationListResponse {
  items: VideoAnnotation[];
  total: number;
}

export interface AnnotationCreatePayload {
  timestamp: number;
  duration: number;
  type: AnnotationType;
  category: AnnotationCategory;
  target?: AnnotationTarget | null;
  label: string;
  explanation?: string;
  source: AnnotationSource;
  model_name?: string;
  confidence?: number;
  dim_background?: boolean;
  zoom_factor?: number;
  freeze_frame?: boolean;
}
