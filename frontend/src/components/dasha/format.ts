import type { DashaYearConvention, TraditionalDuration } from '../../types/dasha.ts'

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

// Dates are read from the ISO string's own wall-clock fields (already converted to
// the birth time zone by the server), never re-interpreted in the browser's zone.
export function formatDate(iso: string): string {
  const [year, month, day] = iso.slice(0, 10).split('-').map(Number)
  return `${day} ${MONTHS[month - 1]} ${year}`
}

export function formatDateTime(iso: string): string {
  return `${formatDate(iso)}, ${iso.slice(11, 16)}`
}

export function formatYmd(d: TraditionalDuration, style: 'short' | 'long' = 'short'): string {
  if (style === 'long') {
    const unit = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`
    return [unit(d.years, 'year'), unit(d.months, 'month'), unit(d.days, 'day')].join(', ')
  }
  return `${d.years}y ${d.months}m ${d.days}d`
}

export function formatYears(years: number): string {
  return `${Number.isInteger(years) ? years : years.toFixed(2)} years`
}

/**
 * The precise balance already returned by the API (`balance.years` /
 * `balance.days`), labelled with the year convention it was computed under.
 * This is a display label only; the numbers themselves come straight from
 * the server, never recomputed in the browser.
 */
export function formatPreciseBalance(years: number, days: number, yearLengthDays: number): string {
  return `≈ ${years.toFixed(4)} Dasha years (${days.toFixed(2)} days, under the ${yearLengthDays}-day year convention)`
}

/** Whole days between two UTC instants (positive when `to` is after `from`). */
export function daysBetweenUtc(fromIso: string, toIso: string): number {
  return (Date.parse(toIso) - Date.parse(fromIso)) / 86_400_000
}

/**
 * Approximate "y m d" traditional notation (12 x 30-day months) for an
 * arbitrary span of days, using the same 1/360-of-a-year notation as the
 * API's `traditional_duration`. Used only to describe the portion of a
 * period that is visible after birth; the authoritative boundaries remain
 * the ISO instants returned by the API, never this helper.
 */
export function approximateTraditionalDuration(days: number, yearLengthDays: number): TraditionalDuration {
  const notationDays = Math.max(0, Math.round((days * 360) / yearLengthDays))
  const years = Math.floor(notationDays / 360)
  const afterYears = notationDays - years * 360
  const months = Math.floor(afterYears / 30)
  const remainingDays = afterYears - months * 30
  return { years, months, days: remainingDays }
}

export function pathKey(path: number[]): string {
  return path.join('.')
}

/** Local calendar date (YYYY-MM-DD) of an instant in the device's time zone. */
export function deviceDateString(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export const CONVENTIONS: Record<DashaYearConvention, { label: string; explanation: string }> = {
  julian_365_25: {
    label: '365.25-day year (default)',
    explanation:
      'One Dasha year is taken as 365.25 days (a Julian year). This is the convention most widely used by modern Jyotish software, but classical texts do not fix the length of a Dasha year, so it is a convention rather than a universally correct value.',
  },
  savana_360: {
    label: '360-day Savana year',
    explanation:
      'One Dasha year is taken as a Savana year of 360 days (12 months of 30 days), as followed by some traditional schools. Period boundaries come earlier than with 365.25-day years: about 100 days earlier over a 19-year Saturn Mahadasha.',
  },
}
