import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Lock, ShieldAlert } from 'lucide-react'
import { Link } from 'react-router-dom'
import {
  fetchLicensingStatus,
  sendTrialHeartbeat,
  startTrialAccess,
} from '../lib/api'
import type { EntitlementStatus, FeaturePolicyItem } from '../types/licensing'

interface LicensingContextValue {
  entitlement: EntitlementStatus | null
  isLoading: boolean
  networkUnavailable: boolean
  hasFeature: (featureKey: string) => boolean
  getFeatureDefinition: (featureKey: string) => FeaturePolicyItem | undefined
  refreshEntitlement: () => Promise<void>
  beginOrResumeTrial: () => Promise<void>
}

const LicensingContext = createContext<LicensingContextValue | null>(null)

export function LicensingProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [networkUnavailable, setNetworkUnavailable] = useState(false)
  const autoPausedRef = useRef(false)

  const { data: entitlement = null, isLoading, isError } = useQuery({
    queryKey: ['licensing-status'],
    queryFn: async () => {
      try {
        const res = await fetchLicensingStatus()
        setNetworkUnavailable(false)
        return res
      } catch (err) {
        setNetworkUnavailable(true)
        throw err
      }
    },
    refetchInterval: 60000,
    retry: 1,
  })

  useEffect(() => {
    if (isError) setNetworkUnavailable(true)
  }, [isError])

  // Periodic active trial heartbeat while window is visible; pause automatically when closed/hidden
  useEffect(() => {
    if (!entitlement || entitlement.state !== 'ACTIVE') return

    const heartbeatTimer = window.setInterval(() => {
      if (document.visibilityState !== 'visible') return
      void sendTrialHeartbeat()
        .then((updated) => {
          setNetworkUnavailable(false)
          queryClient.setQueryData(['licensing-status'], updated)
        })
        .catch(() => {
          setNetworkUnavailable(true)
        })
    }, 30000)

    const onVisibilityChange = () => {
      if (document.visibilityState === 'hidden') {
        autoPausedRef.current = true
        if (navigator.sendBeacon) {
          navigator.sendBeacon('/api/v1/licensing/trial/pause')
        }
      } else if (document.visibilityState === 'visible' && autoPausedRef.current) {
        autoPausedRef.current = false
        void startTrialAccess()
          .then((res) => queryClient.setQueryData(['licensing-status'], res))
          .catch(() => setNetworkUnavailable(true))
      }
    }

    const onPageHide = () => {
      if (navigator.sendBeacon) {
        navigator.sendBeacon('/api/v1/licensing/trial/pause')
      }
    }

    document.addEventListener('visibilitychange', onVisibilityChange)
    window.addEventListener('pagehide', onPageHide)
    return () => {
      window.clearInterval(heartbeatTimer)
      document.removeEventListener('visibilitychange', onVisibilityChange)
      window.removeEventListener('pagehide', onPageHide)
    }
  }, [entitlement?.state, queryClient])

  const refreshEntitlement = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: ['licensing-status'] })
  }, [queryClient])

  const beginOrResumeTrial = useCallback(async () => {
    const updated = await startTrialAccess()
    setNetworkUnavailable(false)
    queryClient.setQueryData(['licensing-status'], updated)
  }, [queryClient])

  const hasFeature = useCallback(
    (featureKey: string) => {
      if (!entitlement) return false
      return entitlement.authorized_features.includes(featureKey)
    },
    [entitlement],
  )

  const getFeatureDefinition = useCallback(
    (featureKey: string) =>
      entitlement?.feature_matrix.find((f) => f.key === featureKey),
    [entitlement],
  )

  return (
    <LicensingContext.Provider
      value={{
        entitlement,
        isLoading,
        networkUnavailable,
        hasFeature,
        getFeatureDefinition,
        refreshEntitlement,
        beginOrResumeTrial,
      }}
    >
      {children}
    </LicensingContext.Provider>
  )
}

export function useLicensing() {
  const ctx = useContext(LicensingContext)
  if (!ctx) {
    throw new Error('useLicensing must be used inside LicensingProvider')
  }
  return ctx
}

export function FeatureGateNotice({
  featureKey,
  title,
  children,
}: {
  featureKey: string
  title?: string
  children: ReactNode
}) {
  const { entitlement, hasFeature, getFeatureDefinition, isLoading } = useLicensing()

  if (isLoading || hasFeature(featureKey)) {
    return <>{children}</>
  }

  const def = getFeatureDefinition(featureKey)
  const state = entitlement?.state ?? 'NOT_STARTED'
  const needsActivation = def?.tier === 'activated_only' || state === 'EXPIRED'

  return (
    <div className="space-y-2 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-100">
      <div className="flex items-start gap-2">
        {needsActivation ? (
          <Lock className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
        ) : (
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
        )}
        <div className="space-y-1">
          <p className="font-semibold text-white">
            {title || def?.label || 'Feature Access Restricted'}
          </p>
          <p className="text-amber-200/90">
            {def?.tier === 'activated_only'
              ? 'This capability requires an Activated Surgical AI License Key. Saved lessons and WebVTT captions remain accessible.'
              : state === 'EXPIRED'
                ? 'Your 10-hour trial allowance has expired. Activate a license key to unlock new processing. Existing saved videos and notes remain viewable.'
                : `Trial status is ${state.replace('_', ' ')}. Start or resume your 10-hour cumulative trial or activate a license key to unlock this operation.`}
          </p>
          <Link
            to="/license"
            className="mt-1 inline-flex items-center gap-1 rounded bg-cyan-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-cyan-400"
          >
            Open Access &amp; License Screen
          </Link>
        </div>
      </div>
    </div>
  )
}
