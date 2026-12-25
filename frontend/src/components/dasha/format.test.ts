import { describe, expect, it } from 'vitest'

import {
  approximateTraditionalDuration,
  daysBetweenUtc,
  deviceDateString,
  formatDate,
  formatDateTime,
  formatPreciseBalance,
  formatYears,
  formatYmd,
  pathKey,
} from './format.ts'

describe('dasha formatting', () => {
  it('formats dates from the ISO wall-clock fields, ignoring the browser time zone', () => {
    expect(formatDate('1965-09-10T07:56:09.597035+05:30')).toBe('10 Sep 1965')
    expect(formatDate('2025-12-31T23:59:59-05:00')).toBe('31 Dec 2025')
    expect(formatDate('1850-03-01T00:00:00+05:53:28')).toBe('1 Mar 1850')
    expect(formatDateTime('2026-10-20T12:00:00+05:30')).toBe('20 Oct 2026, 12:00')
  })

  it('formats durations', () => {
    expect(formatYmd({ years: 18, months: 0, days: 26 })).toBe('18y 0m 26d')
    expect(formatYmd({ years: 1, months: 1, days: 1 }, 'long')).toBe('1 year, 1 month, 1 day')
    expect(formatYears(19)).toBe('19 years')
    expect(formatYears(0.3)).toBe('0.30 years')
    expect(pathKey([6, 1, 2])).toBe('6.1.2')
  })

  it('derives the device-local calendar date', () => {
    expect(deviceDateString(new Date(2000, 0, 1, 12))).toBe('2000-01-01')
  })

  it('labels the precise balance with the year convention it was computed under', () => {
    expect(formatPreciseBalance(18.073458362, 6601.330667, 365.25)).toBe(
      '≈ 18.0735 Dasha years (6601.33 days, under the 365.25-day year convention)',
    )
    expect(formatPreciseBalance(18.073458362, 6505.055, 360)).toBe(
      '≈ 18.0735 Dasha years (6505.06 days, under the 360-day year convention)',
    )
  })

  it('computes whole days between two UTC instants from their ISO strings alone', () => {
    expect(daysBetweenUtc('2000-01-01T00:00:00Z', '2000-01-11T00:00:00Z')).toBe(10)
    expect(daysBetweenUtc('2000-01-11T00:00:00Z', '2000-01-01T00:00:00Z')).toBe(-10)
  })

  it('converts a day count into the traditional 12 x 30-day notation', () => {
    expect(approximateTraditionalDuration(760.3744166319444, 365.25)).toEqual({ years: 2, months: 0, days: 29 })
    expect(approximateTraditionalDuration(0, 365.25)).toEqual({ years: 0, months: 0, days: 0 })
    // Never negative, even if called with a (nonsensical) negative span.
    expect(approximateTraditionalDuration(-5, 365.25)).toEqual({ years: 0, months: 0, days: 0 })
  })
})
