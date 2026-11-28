export type TrialState =
  | 'NOT_STARTED'
  | 'ACTIVE'
  | 'PAUSED'
  | 'EXPIRED'
  | 'ACTIVATED'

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
  offline_policy_notice: string
  security_boundary_notice: string
  educational_disclaimer: string
}
