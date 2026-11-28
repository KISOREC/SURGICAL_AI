import type { KnowledgeReference } from './video'

export type SimulationSessionStatus = 'created' | 'active' | 'paused' | 'completed'

export interface SimulationStatusOverview {
  instrument_adapter: {
    adapter_name: string
    model_version: string
    architecture: string
    ready: boolean
    status: string
    reason: string
    supported_instruments: string[]
  }
  aruco_available: boolean
  aruco_dictionary: string
  frame_drop_policy: string
  default_sampling_fps: number
  max_sampling_fps: number
  max_retained_frames: number
  educational_disclaimer: string
}

export interface SimulationSession {
  id: string
  title: string
  procedure_type: string
  simulation_type: string
  camera_label: string | null
  status: SimulationSessionStatus
  sampling_fps: number
  aruco_enabled: boolean
  drop_policy: string
  started_at: string | null
  paused_at: string | null
  ended_at: string | null
  elapsed_seconds: number
  frames_captured_count: number
  frames_processed_count: number
  frames_dropped_count: number
  last_processing_ms: number | null
  recorded_video_id: string | null
  notes: string | null
  created_at: string
  updated_at: string
}

export interface ArucoMarker2D {
  marker_id: number
  dictionary: string
  center_normalized: { x: number; y: number }
  corners_normalized: Array<{ x: number; y: number }>
  calibrated_3d_pose: boolean
}

export interface SimulationFrame {
  id: string
  session_id: string
  frame_index: number
  timestamp_seconds: number
  width: number | null
  height: number | null
  processing_ms: number
  aruco_markers: ArucoMarker2D[]
  instrument_status: string
  image_url: string
  created_at: string
}

export interface SimulationEvent {
  id: string
  session_id: string
  timestamp: number
  event_type: string
  procedure: string
  observations: Array<Record<string, unknown>>
  instruments: Array<Record<string, unknown>>
  educational_explanation: string | null
  evidence: Record<string, unknown> | null
  model_name: string
  model_version: string
  verification_status: string
  created_at: string
}

export interface SimulationNarrationSegment {
  id: string
  session_id: string
  video_id: string | null
  order_index: number
  curriculum_stage: string | null
  title: string
  script_text: string
  start_timestamp: number
  end_timestamp: number | null
  audio_duration_seconds: number | null
  audio_url: string | null
  tts_engine: string | null
  tts_error: string | null
  teaching_mode: string
  source_references: KnowledgeReference[]
  evidence_classification: string
  created_at: string
}

export interface CurriculumStageDetail {
  stage_index: number
  id: string
  display_name: string
  what_it_covers: string
  why_it_matters: string
  relevant_anatomy: string[]
  relevant_instruments: string[]
  key_terminology: string[]
  learning_questions: string[]
  references: KnowledgeReference[]
  teaching_mode: string
  non_visual_notice: string
}

export interface SimulationEvidenceSummary {
  frame_captured: string[]
  frame_inspected: string[]
  ai_predictions: string[]
  educator_verified: string[]
}

export interface SimulationSessionSummary {
  session_id: string
  title: string
  procedure_type: string
  simulation_type: string
  duration_seconds: number
  started_at: string | null
  ended_at: string | null
  frames_captured_count: number
  frames_processed_count: number
  frames_dropped_count: number
  sampling_fps: number
  aruco_enabled: boolean
  detected_marker_ids: number[]
  aruco_detection_events_count: number
  ai_predictions_summary: string
  student_notes: Array<{
    id: string
    timestamp: number
    kind: string
    title?: string | null
    note: string
  }>
  educator_annotations: Array<{
    id: string
    timestamp: number
    type: string
    category: string
    label: string
    source: string
  }>
  narration_segments_count: number
  total_narrated_seconds: number
  curriculum_stages_covered: string[]
  educational_learning_summary: string
  known_limitations: string[]
  unavailable_features: string[]
  competency_score_notice: string
}

export interface SimulationSessionDetail {
  session: SimulationSession
  recent_frames: SimulationFrame[]
  events: SimulationEvent[]
  narration_segments: SimulationNarrationSegment[]
  evidence_summary: SimulationEvidenceSummary
  summary: SimulationSessionSummary | null
}

export interface SimulationFrameIngestResponse {
  accepted: boolean
  dropped: boolean
  drop_reason: string | null
  frame: SimulationFrame | null
  session: SimulationSession
  evidence_summary: SimulationEvidenceSummary
}

export interface SimulationQuestionResponse {
  session_id: string
  timestamp: number
  question: string
  answer_summary: string
  frame_captured: string[]
  frame_inspected: string[]
  ai_predictions: string[]
  educator_verified: string[]
  established_medical_knowledge: string[]
  uncertain_or_unverified: string[]
  references: KnowledgeReference[]
  llm_provider: string
  educational_disclaimer: string
}

export interface SimulationRecordingUploadResponse {
  session: SimulationSession
  video_id: string
  video_title: string
  lesson_url: string
  narration_segments_linked: number
}

export interface VideoSimulationSync {
  is_live_simulation_recording: boolean
  session: SimulationSession | null
  narration_segments: SimulationNarrationSegment[]
  summary: SimulationSessionSummary | null
  captions_vtt_url: string | null
  combined_export_url: string | null
}
