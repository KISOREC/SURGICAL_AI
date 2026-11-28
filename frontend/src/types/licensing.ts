export type TrialState =
  | 'NOT_STARTED'
  | 'ACTIVE'
  | 'PAUSED'
  | 'EXPIRED'
  | 'ACTIVATED'
  | 'JUDGE_DEMO'

export interface FeaturePolicyItem {
  key: string
  label: string
  tier: 'public' | 'trial_or_activated' | 'activated_only' | 'admin_only'
  description: string
  enabled: boolean
}

export interface EntitlementStatus {
  installation_id: string
  state: TrialState
  trial_allowance_seconds: number
  trial_consumed_seconds: number
  trial_remaining_seconds: number
  trial_offline_grace_seconds: number
  license_active: boolean
  license_status: string | null
  license_plan: string | null
  license_key_hint: string | null
  license_expires_at: string | null
  active_devices: number
  max_devices: number | null
  authorized_features: string[]
  feature_matrix: FeaturePolicyItem[]
  entitlement_token: string
  public_key_pem: string
  judge_demo_active: boolean
  judge_demo_configured: boolean
  judge_demo_profile_name: string | null
  judge_demo_event_name: string | null
  judge_demo_expires_at: string | null
  judge_demo_status_reason: string | null
  offline_policy_notice: string
  security_boundary_notice: string
  educational_disclaimer: string
}

export interface DashboardActivityItem {
  id: string
  kind: string
  title: string
  subtitle: string
  timestamp: string
  route: string
}

export interface DashboardSummary {
  uploaded_videos_count: number
  processed_videos_count: number
  available_lessons_count: number
  simulation_sessions_count: number
  completed_sessions_count: number
  recorded_simulations_count: number
  recent_videos: import('./video').VideoLesson[]
  recent_simulations: import('./simulation').SimulationSession[]
  recent_activity: DashboardActivityItem[]
  system_capabilities: {
    ffmpeg_available: boolean
    phase_model_ready: boolean
    instrument_model_ready: boolean
  }
}
