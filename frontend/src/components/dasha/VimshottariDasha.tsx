import { useEffect, useId, useMemo, useState } from 'react'

import { ApiError } from '../../services/api.ts'
import { birthFieldsFrom, fetchVimshottari } from '../../services/dasha.ts'
import type { DashaPeriod, DashaYearConvention, VimshottariResponse } from '../../types/dasha.ts'
import type { KundliRequest } from '../../types/kundli.ts'
import DashaTimeline from './DashaTimeline.tsx'
import {
  CONVENTIONS,
  deviceDateString,
  formatDate,
  formatDateTime,
  formatPreciseBalance,
  formatYmd,
  pathKey,
} from './format.ts'

interface VimshottariDashaProps {
  request: KundliRequest
  /** Source of the default evaluation instant; injectable for deterministic tests. */
  now?: () => Date
}

function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : 'The Dasha timeline could not be calculated.'
}

function ActivePeriod({ label, period }: { label: string; period: DashaPeriod | null }) {
  if (!period) return null
  return (
    // Label, lord and date range each sit on their own line so the date
    // range never has to compete for width with the label on narrow cards,
    // which previously caused it to wrap mid-way.
    <div className="flex flex-col gap-0.5">
      <dt className="text-xs uppercase tracking-wide text-gold-300/70">{label}</dt>
      <dd className="text-ivory-50">
        <div className="font-semibold">{period.lord_name}</div>
        <div className="text-sm tabular-nums text-ivory-200/65">
          {formatDate(period.start_local)} – {formatDate(period.end_local)}
        </div>
      </dd>
    </div>
  )
}

export default function VimshottariDasha({ request, now = () => new Date() }: VimshottariDashaProps) {
  const uid = useId()
  const [convention, setConvention] = useState<DashaYearConvention>('julian_365_25')
  const [evaluation, setEvaluation] = useState(() => now().toISOString())
  const [data, setData] = useState<VimshottariResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [expandedMahadashas, setExpandedMahadashas] = useState<Set<number>>(new Set())
  const [expandedAntardashas, setExpandedAntardashas] = useState<Set<string>>(new Set())
  const [pratyantardashas, setPratyantardashas] = useState<Record<string, DashaPeriod[]>>({})
  const [loadingPd, setLoadingPd] = useState<string | null>(null)
  const [pdError, setPdError] = useState<{ key: string; message: string } | null>(null)

  const birth = useMemo(() => birthFieldsFrom(request), [request])

  // Pratyantardasha dates depend on the birth details and year convention only.
  useEffect(() => {
    setPratyantardashas({})
    setExpandedAntardashas(new Set())
    setPdError(null)
  }, [birth, convention])

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError(null)
    fetchVimshottari(
      { ...birth, dasha: { year_convention: convention, evaluation_datetime: evaluation } },
      controller.signal,
    )
      .then((result) => {
        // A stale request can still resolve after a newer one was issued (the
        // abort signal races the network); ignore it so it never overwrites
        // a more recent result.
        if (controller.signal.aborted) return
        setData(result)
        const active = result.evaluation?.mahadasha?.index
        const birthIndex = result.mahadashas.find((md) => md.is_birth_mahadasha)?.index ?? 0
        setExpandedMahadashas((prev) => (prev.size ? prev : new Set([active ?? birthIndex])))
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        setData(null)
        setError(errorMessage(err))
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [birth, convention, evaluation])

  const dataMatchesSelection = data?.calculation.year_convention === convention
  const activePaths = useMemo(() => {
    const ev = dataMatchesSelection ? data?.evaluation : null
    const periods = [ev?.mahadasha, ev?.antardasha, ev?.pratyantardasha]
    return new Set(periods.filter((p): p is DashaPeriod => Boolean(p)).map((p) => pathKey(p.path)))
  }, [data, dataMatchesSelection])

  function toggleMahadasha(index: number) {
    setExpandedMahadashas((prev) => {
      const next = new Set(prev)
      if (next.has(index)) next.delete(index)
      else next.add(index)
      return next
    })
  }

  async function toggleAntardasha(mahadasha: number, antardasha: number) {
    const key = `${mahadasha}.${antardasha}`
    const opening = !expandedAntardashas.has(key)
    setExpandedAntardashas((prev) => {
      const next = new Set(prev)
      if (opening) next.add(key)
      else next.delete(key)
      return next
    })
    if (!opening || pratyantardashas[key]) return
    setLoadingPd(key)
    setPdError(null)
    try {
      const result = await fetchVimshottari({
        ...birth,
        dasha: {
          year_convention: convention,
          evaluation_datetime: evaluation,
          pratyantardasha_for: [{ mahadasha, antardasha }],
        },
      })
      const periods = result.mahadashas[mahadasha]?.antardashas?.[antardasha]?.pratyantardashas
      if (periods) setPratyantardashas((prev) => ({ ...prev, [key]: periods }))
    } catch (err) {
      setPdError({ key, message: errorMessage(err) })
    } finally {
      setLoadingPd((current) => (current === key ? null : current))
    }
  }

  function changeEvaluationDate(value: string) {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value)
    if (!match) return
    const [, y, m, d] = match.map(Number)
    // Midday on the chosen date in the device's time zone avoids date-line surprises.
    setEvaluation(new Date(y, m - 1, d, 12, 0, 0).toISOString())
  }

  const selected = CONVENTIONS[convention]
  // `data` can briefly hold a result fetched under a convention the user has
  // since changed away from (the new request is still in flight). Treat it
  // as not-yet-ready rather than showing its (now wrong) dates dimmed under
  // the newly selected convention label.
  const ready = data !== null && dataMatchesSelection
  const ev = data && dataMatchesSelection ? data.evaluation : null

  return (
    <section aria-labelledby={`${uid}-heading`} className="space-y-6">
      <header>
        <h3 id={`${uid}-heading`} className="font-display text-2xl text-ivory-50">
          Vimshottari Dasha
        </h3>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ivory-200/75">
          The traditional 120-year sequence of planetary periods, counted from the Moon&apos;s Nakshatra at birth.
          Each Mahadasha divides into Antardashas, and each Antardasha into Pratyantardashas.
        </p>
      </header>

      <div className="grid gap-4 rounded-2xl border border-ivory-200/10 bg-navy-900/50 p-4 sm:grid-cols-2 sm:p-5">
        <div>
          <label htmlFor={`${uid}-convention`} className="mb-1.5 block text-sm font-medium text-ivory-100">
            Dasha-year convention
          </label>
          <select
            id={`${uid}-convention`}
            value={convention}
            onChange={(e) => setConvention(e.target.value as DashaYearConvention)}
            aria-describedby={`${uid}-convention-help`}
            className="w-full rounded-xl border border-ivory-200/15 bg-navy-950/60 px-3.5 py-2.5 text-ivory-50 focus-visible:border-gold-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/40"
          >
            {Object.entries(CONVENTIONS).map(([value, { label }]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
          <p id={`${uid}-convention-help`} className="mt-2 text-xs leading-relaxed text-ivory-200/65">
            {selected.explanation}
          </p>
        </div>
        <div>
          <label htmlFor={`${uid}-evaluation`} className="mb-1.5 block text-sm font-medium text-ivory-100">
            Evaluation date
          </label>
          <div className="flex gap-2">
            <input
              id={`${uid}-evaluation`}
              type="date"
              min="1800-01-01"
              max="2240-12-31"
              value={deviceDateString(new Date(evaluation))}
              onChange={(e) => changeEvaluationDate(e.target.value)}
              aria-describedby={`${uid}-evaluation-help`}
              className="w-full rounded-xl border border-ivory-200/15 bg-navy-950/60 px-3.5 py-2.5 text-ivory-50 focus-visible:border-gold-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/40"
            />
            <button
              type="button"
              onClick={() => setEvaluation(now().toISOString())}
              className="shrink-0 rounded-xl border border-gold-500/40 px-3 text-sm text-gold-200 transition hover:bg-gold-500/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/60"
            >
              Today
            </button>
          </div>
          <p id={`${uid}-evaluation-help`} className="mt-2 text-xs leading-relaxed text-ivory-200/65">
            The active periods below are marked for this date (defaults to today on your device).
          </p>
        </div>
      </div>

      {loading && !ready && (
        <p role="status" className="text-sm text-ivory-200/70">
          {data === null ? 'Calculating Dasha timeline…' : 'Recalculating for the selected year convention…'}
        </p>
      )}
      {error && (
        <p role="alert" className="rounded-xl bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </p>
      )}

      {data && dataMatchesSelection && (
        <div className={`space-y-6 transition-opacity ${loading ? 'opacity-60' : ''}`} aria-busy={loading}>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-2xl border border-ivory-200/15 bg-navy-900/60 p-5">
              <p className="text-xs font-medium uppercase tracking-wide text-gold-300/70">Birth Mahadasha</p>
              <p className="mt-1.5 font-display text-2xl font-semibold text-ivory-50">{data.balance.lord_name}</p>
              <p className="mt-1 text-sm text-ivory-200/80">
                Balance at birth (traditional notation, 12 × 30-day months):{' '}
                <strong className="text-ivory-50">{formatYmd(data.balance.traditional, 'long')}</strong>
              </p>
              <p className="mt-0.5 text-xs text-ivory-200/55">
                {formatPreciseBalance(data.balance.years, data.balance.days, data.calculation.year_length_days)}
              </p>
              <p className="mt-1 text-sm text-ivory-200/70">Ends {formatDate(data.balance.end_local)}</p>
              <p className="mt-2 text-xs text-ivory-200/55">
                Moon in {data.moon.nakshatra.name} pada {data.moon.pada},{' '}
                {(data.moon.fraction_elapsed * 100).toFixed(2)}% through the Nakshatra.
              </p>
            </div>
            <div
              className="rounded-2xl border-2 border-gold-400 bg-gradient-to-br from-gold-500/15 to-navy-900/70 p-5"
              aria-live="polite"
            >
              <p className="text-xs font-semibold uppercase tracking-wider text-gold-300">Active Dasha</p>
              {ev && (
                <p className="mt-1 text-sm text-ivory-200/75">
                  As of {formatDateTime(ev.datetime_local)} ({data.birth_details.timezone})
                </p>
              )}
              {ev?.status === 'active' ? (
                <dl className="mt-3 space-y-2">
                  <ActivePeriod label="Mahadasha" period={ev.mahadasha} />
                  <ActivePeriod label="Antardasha" period={ev.antardasha} />
                  <ActivePeriod label="Pratyantardasha" period={ev.pratyantardasha} />
                </dl>
              ) : (
                <p className="mt-3 text-sm text-ivory-200/80">
                  {ev?.status === 'before_birth'
                    ? 'The evaluation date is before birth.'
                    : 'The evaluation date is outside the calculated timeline.'}
                </p>
              )}
            </div>
          </div>

          <DashaTimeline
            mahadashas={data.mahadashas}
            birthLocal={data.birth_details.local_datetime}
            birthUtc={data.birth_details.utc_datetime}
            yearLengthDays={data.calculation.year_length_days}
            birthBalance={data.balance}
            activePaths={activePaths}
            expandedMahadashas={expandedMahadashas}
            onToggleMahadasha={toggleMahadasha}
            expandedAntardashas={expandedAntardashas}
            onToggleAntardasha={toggleAntardasha}
            pratyantardashas={pratyantardashas}
            loadingPratyantardasha={loadingPd}
            pratyantardashaError={pdError}
          />

          <details className="group rounded-2xl border border-ivory-200/10 bg-navy-900/40 p-5 text-sm">
            <summary className="cursor-pointer list-none font-medium text-ivory-100 marker:content-none">
              <span className="inline-flex items-center gap-2">
                How these dates are calculated
                <span className="text-ivory-200/40 transition group-open:rotate-180">⌄</span>
              </span>
            </summary>
            <ul className="mt-3 list-disc space-y-1.5 pl-5 leading-relaxed text-ivory-200/75">
              <li>
                Sequence: {data.calculation.sequence.map((s) => `${s.lord[0].toUpperCase()}${s.lord.slice(1)} ${s.years}`).join(', ')}{' '}
                ({data.calculation.total_years} years).
              </li>
              <li>
                Year length: {data.calculation.year_length_days} days. Durations shown as “y m d” use the traditional
                notation of 12 months of 30 days.
              </li>
              <li>
                The birth balance uses the full-precision sidereal ({data.calculation.ayanamsa}) Moon longitude.
                Dates are calculated in UTC and shown in {data.birth_details.timezone}, including historical offsets.
              </li>
              <li>
                Periods start on the date shown and end at the start of the next; times of day are not shown. Dates
                far in the future assume today&apos;s time-zone rules.
              </li>
            </ul>
          </details>

          <p className="rounded-xl border border-gold-500/20 bg-navy-900/50 p-4 text-sm leading-relaxed text-ivory-200/80">
            {data.disclaimer}
          </p>
        </div>
      )}
    </section>
  )
}
