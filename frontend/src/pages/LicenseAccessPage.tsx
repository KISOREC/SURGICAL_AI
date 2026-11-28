import { type FormEvent, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import {
  AlertTriangle,
  Award,
  CheckCircle2,
  Clock,
  KeyRound,
  Lock,
  Pause,
  Play,
  ShieldCheck,
  Stethoscope,
  Unlock,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import {
  activateLicenseKey,
  deactivateLicenseKey,
  formatTrialHoursMinutes,
  pauseTrialAccess,
  startTrialAccess,
} from '../lib/api'
import { useLicensing } from '../licensing/LicensingContext'

function extractErrorMessage(err: unknown, fallback: string): string {
  const maybeAxios = err as { response?: { data?: { detail?: unknown } } }
  const detail = maybeAxios?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (detail && typeof detail === 'object' && 'message' in detail) {
    return String((detail as { message: string }).message)
  }
  if (err instanceof Error) return err.message
  return fallback
}

export function LicenseAccessPage() {
  const queryClient = useQueryClient()
  const { entitlement, isLoading, networkUnavailable } = useLicensing()

  const [activationKey, setActivationKey] = useState('')
  const [deviceLabel, setDeviceLabel] = useState('Local Workstation')
  const [statusError, setStatusError] = useState<string | null>(null)
  const [statusNotice, setStatusNotice] = useState<string | null>(null)

  const startMutation = useMutation({
    mutationFn: startTrialAccess,
    onSuccess: (updated) => {
      setStatusError(null)
      setStatusNotice(
        updated.state === 'ACTIVE'
          ? '10-hour cumulative trial is active.'
          : 'Trial updated.',
      )
      queryClient.setQueryData(['licensing-status'], updated)
    },
    onError: (err) => {
      setStatusError(extractErrorMessage(err, 'Unable to start trial access.'))
    },
  })

  const pauseMutation = useMutation({
    mutationFn: pauseTrialAccess,
    onSuccess: (updated) => {
      setStatusError(null)
      setStatusNotice('Trial paused. Remaining time is preserved cleanly.')
      queryClient.setQueryData(['licensing-status'], updated)
    },
    onError: (err) => {
      setStatusError(extractErrorMessage(err, 'Unable to pause trial cleanly.'))
    },
  })

  const activateMutation = useMutation({
    mutationFn: () =>
      activateLicenseKey({
        activation_key: activationKey.trim(),
        device_label: deviceLabel.trim() || undefined,
      }),
    onSuccess: (updated) => {
      setStatusError(null)
      setActivationKey('')
      setStatusNotice(
        `License activated (${updated.license_plan ?? 'Activated'}). Signed Ed25519 entitlement verified.`,
      )
      queryClient.setQueryData(['licensing-status'], updated)
    },
    onError: (err) => {
      setStatusNotice(null)
      setStatusError(extractErrorMessage(err, 'License key validation failed.'))
    },
  })

  const deactivateMutation = useMutation({
    mutationFn: deactivateLicenseKey,
    onSuccess: (updated) => {
      setStatusError(null)
      setStatusNotice('Device slot released cleanly. You may now transfer this key.')
      queryClient.setQueryData(['licensing-status'], updated)
    },
    onError: (err) => {
      setStatusError(extractErrorMessage(err, 'Failed to release device slot.'))
    },
  })

  const handleActivate = (e: FormEvent) => {
    e.preventDefault()
    if (!activationKey.trim()) {
      setStatusError('Enter your Surgical AI license activation key.')
      return
    }
    activateMutation.mutate()
  }

  const pctUsed = entitlement
    ? Math.min(
        100,
        Math.round(
          (entitlement.trial_consumed_seconds /
            Math.max(1, entitlement.trial_allowance_seconds)) *
            100,
        ),
      )
    : 0

  return (
    <div className="space-y-6">
      {/* Product Identity & Summary */}
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white shadow-xs p-6">
        <div className="flex items-start gap-3">
          <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3 text-cyan-600">
            <Stethoscope className="h-7 w-7" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-2xl font-bold text-slate-900">Surgical AI v0.1 Access</h1>
              <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-cyan-700">
                Team NEURAL ADMINS
              </span>
            </div>
            <p className="mt-1 max-w-2xl text-xs leading-relaxed text-slate-700">
              Start or resume your <strong>10-hour cumulative evaluation trial</strong> or unlock
              full capabilities with a server-validated, Ed25519-signed license key. Your saved
              lessons, study notes, and recordings are never deleted if trial time expires.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/library"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-100"
          >
            Go to Video Library
          </Link>
          <Link
            to="/simulation"
            className="rounded-lg bg-cyan-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-cyan-700"
          >
            Go to Live Simulation
          </Link>
        </div>
      </section>

      {entitlement?.judge_demo_active && (
        <section className="rounded-2xl border border-cyan-500/35 bg-gradient-to-br from-cyan-50 to-white p-5 text-xs">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-400/40 bg-cyan-500/15 px-2.5 py-0.5 font-semibold text-cyan-800">
                  <Award className="h-3.5 w-3.5" />
                  Authorized Judge Demonstration Active
                </span>
                <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[10px] text-slate-700">
                  {entitlement.judge_demo_profile_name ?? 'Competition Judge Demonstration'}
                </span>
              </div>
              <p className="pt-1 text-slate-800">
                Event: <strong>{entitlement.judge_demo_event_name ?? 'Evaluation'}</strong>
                {entitlement.judge_demo_expires_at
                  ? ` • Valid until ${new Date(entitlement.judge_demo_expires_at).toLocaleString()}`
                  : ' • Open demonstration window'}
              </p>
              <p className="text-[11px] text-slate-500">
                Configured explicitly via backend server environment settings. Approved workflow
                features are authorized without consuming 10-hour trial time or exposing admin
                credentials. Normal licensing resumes automatically when demo mode is disabled or
                expired.
              </p>
            </div>
          </div>
        </section>
      )}

      {entitlement && !entitlement.judge_demo_active && entitlement.judge_demo_status_reason && (
        <div className="rounded-xl border border-slate-300 bg-white shadow-xs p-4 text-xs text-slate-700">
          <strong className="text-slate-900">Judge Demo Window Notice: </strong>
          {entitlement.judge_demo_status_reason}
        </div>
      )}

      {networkUnavailable && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-800">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            Licensing authority service is currently unreachable. Retry when backend connectivity
            is restored; unlimited offline trial operation is disabled.
          </span>
        </div>
      )}

      {statusError && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-800">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{statusError}</span>
        </div>
      )}

      {statusNotice && (
        <div className="flex items-start gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-800">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{statusNotice}</span>
        </div>
      )}

      {isLoading || !entitlement ? (
        <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-8 text-center text-sm text-slate-500">
          Verifying server-side licensing and Ed25519 entitlement state...
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Trial Access Panel */}
          <section className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-xs p-5 text-xs">
            <div className="flex items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Clock className="h-4 w-4 text-cyan-600" />
                10-Hour Cumulative Trial Access
              </h2>
              <span
                className={`rounded px-2 py-0.5 font-mono text-[11px] font-semibold ${
                  entitlement.state === 'ACTIVATED' || entitlement.state === 'ACTIVE'
                    ? 'bg-emerald-500/15 text-emerald-700'
                    : entitlement.state === 'EXPIRED'
                      ? 'bg-rose-500/15 text-rose-700'
                      : 'bg-amber-500/15 text-amber-700'
                }`}
              >
                {entitlement.state}
              </span>
            </div>

            <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-baseline justify-between">
                <span className="text-slate-500">Remaining Trial Time</span>
                <span className="font-mono text-lg font-bold text-slate-900">
                  {formatTrialHoursMinutes(entitlement.trial_remaining_seconds)}
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className={`h-full transition-all ${
                    entitlement.state === 'EXPIRED' ? 'bg-rose-500' : 'bg-cyan-400'
                  }`}
                  style={{ width: `${Math.max(0, 100 - pctUsed)}%` }}
                />
              </div>
              <div className="flex items-center justify-between text-[11px] text-slate-500">
                <span>
                  Used: {formatTrialHoursMinutes(entitlement.trial_consumed_seconds)} (
                  {Math.round(entitlement.trial_consumed_seconds)}s)
                </span>
                <span>Allowance: 10h 00m (36,000s)</span>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              {(entitlement.state === 'NOT_STARTED' || entitlement.state === 'PAUSED') && (
                <button
                  type="button"
                  onClick={() => startMutation.mutate()}
                  disabled={startMutation.isPending}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                >
                  <Play className="h-3.5 w-3.5" />
                  {entitlement.state === 'NOT_STARTED' ? 'Start 10-Hour Trial' : 'Continue Trial'}
                </button>
              )}

              {entitlement.state === 'ACTIVE' && (
                <button
                  type="button"
                  onClick={() => pauseMutation.mutate()}
                  disabled={pauseMutation.isPending}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-amber-400 px-3.5 py-2 font-semibold text-slate-900 hover:bg-amber-300 disabled:opacity-50"
                >
                  <Pause className="h-3.5 w-3.5" />
                  Pause Trial
                </button>
              )}
            </div>

            <div className="space-y-1 text-[11px] leading-relaxed text-slate-500">
              <p>{entitlement.offline_policy_notice}</p>
              <p>
                Closing the browser automatically pauses the trial clock. When your trial allowance
                reaches zero, new AI/simulation/upload actions pause until a license key is
                activated, while saved media and notes remain accessible.
              </p>
            </div>
          </section>

          {/* License Activation Panel */}
          <section className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-xs p-5 text-xs">
            <div className="flex items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <KeyRound className="h-4 w-4 text-emerald-600" />
                License Key Activation
              </h2>
              {entitlement.license_active ? (
                <span className="inline-flex items-center gap-1 rounded bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  LICENSE ACTIVE
                </span>
              ) : (
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
                  {entitlement.license_status ? entitlement.license_status.toUpperCase() : 'UNACTIVATED'}
                </span>
              )}
            </div>

            {entitlement.license_active ? (
              <div className="space-y-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-[11px]">
                <p className="font-semibold text-emerald-800">
                  Plan: {entitlement.license_plan} ({entitlement.license_key_hint})
                </p>
                <p className="text-slate-800">
                  Device Slots Used: {entitlement.active_devices} /{' '}
                  {entitlement.max_devices ?? 1}
                </p>
                <p className="text-slate-800">
                  Expiry:{' '}
                  {entitlement.license_expires_at
                    ? new Date(entitlement.license_expires_at).toLocaleDateString()
                    : 'No fixed expiry'}
                </p>
                <button
                  type="button"
                  onClick={() => deactivateMutation.mutate()}
                  disabled={deactivateMutation.isPending}
                  className="inline-flex items-center gap-1 rounded border border-rose-400/50 bg-rose-500/15 px-2.5 py-1 font-semibold text-rose-800 hover:bg-rose-500/25"
                >
                  Deactivate Device Slot (Transfer License)
                </button>
              </div>
            ) : (
              <form onSubmit={handleActivate} className="space-y-3">
                <div>
                  <label className="mb-1 block font-medium text-slate-700">
                    Activation Key
                  </label>
                  <input
                    type="text"
                    value={activationKey}
                    onChange={(e) => setActivationKey(e.target.value)}
                    placeholder="SURG-XXXX-XXXX-XXXX-XXXX"
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-slate-900 placeholder:text-slate-600 focus:border-cyan-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium text-slate-700">
                    Device Label
                  </label>
                  <input
                    type="text"
                    value={deviceLabel}
                    onChange={(e) => setDeviceLabel(e.target.value)}
                    placeholder="Simulation Lab PC"
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-slate-900 focus:border-cyan-500 focus:outline-none"
                  />
                </div>
                <button
                  type="submit"
                  disabled={activateMutation.isPending}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-4 py-2 font-semibold text-white hover:bg-cyan-700 disabled:opacity-50"
                >
                  <Unlock className="h-3.5 w-3.5" />
                  {activateMutation.isPending ? 'Validating License...' : 'Activate Key'}
                </button>
              </form>
            )}

            <p className="text-[11px] leading-relaxed text-slate-500">
              {entitlement.security_boundary_notice}
            </p>
          </section>
        </div>
      )}

      {/* Centralized Policy Matrix */}
      {entitlement && (
        <section className="space-y-3 rounded-xl border border-slate-200 bg-white shadow-xs p-5 text-xs">
          <h2 className="text-sm font-semibold text-slate-900">
            Feature Entitlement Policy ({entitlement.state})
          </h2>
          <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
            {entitlement.feature_matrix.map((item) => (
              <div
                key={item.key}
                className={`rounded-lg border p-3 ${
                  item.enabled
                    ? 'border-emerald-500/25 bg-slate-50/60'
                    : 'border-slate-200 bg-slate-50/40 opacity-80'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-900">{item.label}</span>
                  {item.enabled ? (
                    <span className="inline-flex items-center gap-1 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700">
                      <CheckCircle2 className="h-3 w-3" />
                      Allowed
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-amber-700">
                      <Lock className="h-3 w-3" />
                      {item.tier === 'activated_only' ? 'Activated Key' : 'Trial/Key'}
                    </span>
                  )}
                </div>
                <p className="mt-1 text-[11px] text-slate-500">{item.description}</p>
              </div>
            ))}
          </div>
          <p className="border-t border-slate-200 pt-2 text-[11px] text-amber-800">
            {entitlement.educational_disclaimer}
          </p>
        </section>
      )}
    </div>
  )
}
