import { useBackendHealth } from '../hooks/useBackendHealth.ts'

const indicatorClasses = {
  checking: 'bg-gold-400 animate-pulse',
  online: 'bg-emerald-400',
  offline: 'bg-rose-400',
} as const

export default function BackendStatus() {
  const { state, recheck } = useBackendHealth()

  return (
    <div
      className="rounded-2xl border border-gold-500/20 bg-navy-900/70 p-6 shadow-xl shadow-black/30 backdrop-blur"
      aria-live="polite"
    >
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className={`h-3 w-3 rounded-full ${indicatorClasses[state.status]}`} aria-hidden="true" />
          <h3 className="font-display text-xl text-ivory-50">Backend API</h3>
        </div>
        <button
          type="button"
          onClick={() => void recheck()}
          disabled={state.status === 'checking'}
          className="rounded-full border border-gold-500/40 px-4 py-1.5 text-sm text-gold-300 transition hover:bg-gold-500/10 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Check again
        </button>
      </div>

      <div className="mt-4 text-sm text-ivory-200/80">
        {state.status === 'checking' && <p>Checking connection…</p>}

        {state.status === 'online' && (
          <dl className="grid grid-cols-2 gap-x-6 gap-y-2 sm:grid-cols-4">
            <div>
              <dt className="text-ivory-200/50">Status</dt>
              <dd className="font-medium text-emerald-300">Connected</dd>
            </div>
            <div>
              <dt className="text-ivory-200/50">Service</dt>
              <dd className="text-ivory-50">{state.data.service}</dd>
            </div>
            <div>
              <dt className="text-ivory-200/50">Version</dt>
              <dd className="text-ivory-50">
                {state.data.version} (API {state.data.api_version})
              </dd>
            </div>
            <div>
              <dt className="text-ivory-200/50">Environment</dt>
              <dd className="text-ivory-50">{state.data.environment}</dd>
            </div>
          </dl>
        )}

        {state.status === 'offline' && (
          <p>
            <span className="font-medium text-rose-300">Not connected.</span> {state.message} Make sure the
            backend is running.
          </p>
        )}
      </div>
    </div>
  )
}
