import type { Antardasha, DashaPeriod, Mahadasha, VimshottariResponse } from '../../types/dasha.ts'
import { approximateTraditionalDuration, daysBetweenUtc, formatDate, formatYears, formatYmd, pathKey } from './format.ts'

interface DashaTimelineProps {
  mahadashas: Mahadasha[]
  birthLocal: string
  /** UTC instant of birth, used only to compute how much of a straddling period remains after birth. */
  birthUtc: string
  /** Dasha year length in days for the selected convention, used for the same calculation. */
  yearLengthDays: number
  /** The exact, already-rounded birth balance, shown next to the birth Mahadasha's pre-birth note. */
  birthBalance: VimshottariResponse['balance']
  activePaths: Set<string>
  expandedMahadashas: Set<number>
  onToggleMahadasha: (index: number) => void
  expandedAntardashas: Set<string>
  onToggleAntardasha: (mahadasha: number, antardasha: number) => void
  pratyantardashas: Record<string, DashaPeriod[]>
  loadingPratyantardasha: string | null
  pratyantardashaError: { key: string; message: string } | null
}

/** True for exactly the one period at its level that was already under way at birth. */
function straddlesBirth(period: DashaPeriod): boolean {
  return period.starts_before_birth && !period.ends_before_birth
}

/**
 * How much of a period remains after birth, in the traditional "y m d"
 * notation, derived from the API's own UTC timestamps (not a recalculation
 * of the period's boundaries).
 */
function remainingAfterBirth(period: DashaPeriod, birthUtc: string, yearLengthDays: number) {
  return approximateTraditionalDuration(daysBetweenUtc(birthUtc, period.end_utc), yearLengthDays)
}

function BeganBeforeBirthBadge() {
  return (
    <span className="rounded-full border border-ivory-200/30 px-2 py-0.5 text-[0.7rem] font-medium text-ivory-200/70">
      Began before birth
    </span>
  )
}

function ActiveBadge() {
  return (
    <span className="rounded-full bg-gold-500 px-2 py-0.5 text-[0.7rem] font-semibold uppercase tracking-wide text-navy-950">
      Active
    </span>
  )
}

function DateRange({ period, birthLocal }: { period: DashaPeriod; birthLocal: string }) {
  const startsBefore = period.starts_before_birth && !period.ends_before_birth
  return (
    <span className="tabular-nums">
      {formatDate(startsBefore ? birthLocal : period.start_local)} – {formatDate(period.end_local)}
    </span>
  )
}

interface PratyantardashaListProps {
  periods: DashaPeriod[]
  activePaths: Set<string>
  birthUtc: string
  yearLengthDays: number
}

function PratyantardashaList({ periods, activePaths, birthUtc, yearLengthDays }: PratyantardashaListProps) {
  return (
    <ol className="mt-2 space-y-1 border-l border-gold-500/20 pl-3 sm:pl-4" aria-label="Pratyantardasha periods">
      {periods.map((pd) => {
        const active = activePaths.has(pathKey(pd.path))
        const straddling = straddlesBirth(pd)
        return (
          <li
            key={pd.index}
            data-path={pathKey(pd.path)}
            aria-current={active ? 'true' : undefined}
            className={`flex flex-col gap-0.5 rounded-lg px-2.5 py-1.5 text-xs sm:flex-row sm:items-center sm:justify-between ${
              active ? 'bg-gold-500/15 ring-1 ring-gold-400/60' : pd.ends_before_birth ? 'opacity-50' : ''
            }`}
          >
            <span className="flex flex-wrap items-center gap-2 font-medium text-ivory-100">
              {pd.lord_name}
              {active && <ActiveBadge />}
              {straddling && <BeganBeforeBirthBadge />}
            </span>
            <span className="flex flex-wrap gap-x-3 text-ivory-200/70">
              <span className="tabular-nums">
                {formatDate(pd.start_local)} – {formatDate(pd.end_local)}
              </span>
              <span className="text-ivory-200/50">
                {straddling
                  ? `${formatYmd(remainingAfterBirth(pd, birthUtc, yearLengthDays))} from birth (full period ${formatYmd(pd.traditional_duration)})`
                  : formatYmd(pd.traditional_duration)}
              </span>
            </span>
          </li>
        )
      })}
    </ol>
  )
}

interface AntardashaRowProps {
  ad: Antardasha
  birthLocal: string
  birthUtc: string
  yearLengthDays: number
  activePaths: Set<string>
  expanded: boolean
  onToggle: () => void
  periods: DashaPeriod[] | undefined
  loading: boolean
  error: string | null
}

function AntardashaRow({
  ad,
  birthLocal,
  birthUtc,
  yearLengthDays,
  activePaths,
  expanded,
  onToggle,
  periods,
  loading,
  error,
}: AntardashaRowProps) {
  const key = pathKey(ad.path)
  const active = activePaths.has(key)
  const straddling = straddlesBirth(ad)
  const panelId = `pd-panel-${key.replace('.', '-')}`
  return (
    <li
      data-path={key}
      aria-current={active ? 'true' : undefined}
      className={`rounded-xl px-3 py-2.5 ${
        active ? 'bg-gold-500/10 ring-1 ring-gold-400/70' : ad.ends_before_birth ? 'opacity-55' : 'bg-navy-950/30'
      }`}
    >
      <div className="flex flex-col gap-1.5 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-medium text-ivory-50">{ad.lord_name}</span>
          <span className="text-xs text-ivory-200/50">{ad.lord_sanskrit}</span>
          {active && <ActiveBadge />}
          {ad.ends_before_birth && <span className="text-xs text-ivory-200/50">(before birth)</span>}
          {straddling && <BeganBeforeBirthBadge />}
        </div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-ivory-200/75">
          <DateRange period={ad} birthLocal={birthLocal} />
          <span className="text-xs text-ivory-200/50">
            {straddling
              ? `${formatYmd(remainingAfterBirth(ad, birthUtc, yearLengthDays))} from birth (full period ${formatYmd(ad.traditional_duration)})`
              : formatYmd(ad.traditional_duration)}
          </span>
          <button
            type="button"
            onClick={onToggle}
            aria-expanded={expanded}
            aria-controls={panelId}
            aria-label={`${expanded ? 'Hide' : 'Show'} Pratyantardasha periods of ${ad.lord_name} Antardasha`}
            className="inline-flex min-h-8 min-w-8 items-center justify-center rounded-full border border-gold-500/40 px-3 text-xs text-gold-200 transition hover:bg-gold-500/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/60"
          >
            Pratyantar {expanded ? '▴' : '▾'}
          </button>
        </div>
      </div>
      {/* Always rendered (hidden, not unmounted) so `aria-controls` above never
          references a missing element, even while collapsed. */}
      <div id={panelId} hidden={!expanded}>
        {expanded && (
          <>
            {loading && (
              <p className="mt-2 text-xs text-ivory-200/60" role="status">
                Calculating Pratyantardasha…
              </p>
            )}
            {error && !loading && (
              <p className="mt-2 text-xs text-rose-300" role="alert">
                {error}
              </p>
            )}
            {periods && (
              <PratyantardashaList
                periods={periods}
                activePaths={activePaths}
                birthUtc={birthUtc}
                yearLengthDays={yearLengthDays}
              />
            )}
          </>
        )}
      </div>
    </li>
  )
}

export default function DashaTimeline({
  mahadashas,
  birthLocal,
  birthUtc,
  yearLengthDays,
  birthBalance,
  activePaths,
  expandedMahadashas,
  onToggleMahadasha,
  expandedAntardashas,
  onToggleAntardasha,
  pratyantardashas,
  loadingPratyantardasha,
  pratyantardashaError,
}: DashaTimelineProps) {
  return (
    <ol className="space-y-3" aria-label="Mahadasha periods in chronological order">
      {mahadashas.map((md) => {
        const key = pathKey(md.path)
        const active = activePaths.has(key)
        const expanded = expandedMahadashas.has(md.index)
        const panelId = `ad-panel-${md.index}`
        return (
          <li
            key={md.index}
            data-path={key}
            aria-current={active ? 'true' : undefined}
            className={`rounded-2xl border ${
              active
                ? 'border-gold-400 bg-gradient-to-br from-gold-500/10 to-navy-900/70 shadow-lg shadow-gold-500/10'
                : 'border-ivory-200/10 bg-navy-900/60'
            }`}
          >
            <button
              type="button"
              onClick={() => onToggleMahadasha(md.index)}
              aria-expanded={expanded}
              aria-controls={panelId}
              className="flex w-full flex-col gap-2 rounded-2xl px-4 py-3.5 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/60 sm:flex-row sm:items-center sm:justify-between sm:px-5"
            >
              <span className="flex flex-wrap items-center gap-2">
                <span className="font-display text-xl font-semibold text-ivory-50">{md.lord_name}</span>
                <span className="text-sm text-ivory-200/50">{md.lord_sanskrit} Mahadasha</span>
                {md.is_birth_mahadasha && (
                  <span className="rounded-full border border-gold-400/60 px-2 py-0.5 text-[0.7rem] font-semibold uppercase tracking-wide text-gold-200">
                    Birth
                  </span>
                )}
                {active && <ActiveBadge />}
              </span>
              <span className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-ivory-200/80">
                <DateRange period={md} birthLocal={birthLocal} />
                <span className="text-ivory-200/55">
                  {md.is_birth_mahadasha && md.starts_before_birth
                    ? `${formatYmd(birthBalance.traditional)} remaining at birth`
                    : formatYears(md.duration_years)}
                </span>
                <span aria-hidden="true" className="text-gold-300">
                  {expanded ? '▴' : '▾'}
                </span>
              </span>
            </button>
            {md.is_birth_mahadasha && md.starts_before_birth && (
              <p className="-mt-1 px-4 pb-2 text-xs text-ivory-200/55 sm:px-5">
                This Mahadasha began before birth, on {formatDate(md.start_local)}. Its full length is{' '}
                {formatYears(md.duration_years)}; only {formatYmd(birthBalance.traditional, 'long')} remained at
                birth (see the exact balance above).
              </p>
            )}
            {/* Always rendered (hidden, not unmounted) so `aria-controls` above
                never references a missing element while the Mahadasha is collapsed. */}
            <div id={panelId} hidden={!expanded} className="border-t border-ivory-200/10 px-3 pb-4 pt-3 sm:px-5">
              {expanded && md.antardashas && (
                <>
                  <p className="mb-2 text-xs font-medium uppercase tracking-wide text-gold-300/70">
                    Antardasha periods
                  </p>
                  <ol className="space-y-1.5" aria-label={`Antardasha periods of ${md.lord_name} Mahadasha`}>
                    {md.antardashas.map((ad) => {
                      const adKey = pathKey(ad.path)
                      return (
                        <AntardashaRow
                          key={ad.index}
                          ad={ad}
                          birthLocal={birthLocal}
                          birthUtc={birthUtc}
                          yearLengthDays={yearLengthDays}
                          activePaths={activePaths}
                          expanded={expandedAntardashas.has(adKey)}
                          onToggle={() => onToggleAntardasha(md.index, ad.index)}
                          periods={pratyantardashas[adKey]}
                          loading={loadingPratyantardasha === adKey}
                          error={pratyantardashaError?.key === adKey ? pratyantardashaError.message : null}
                        />
                      )
                    })}
                  </ol>
                </>
              )}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
