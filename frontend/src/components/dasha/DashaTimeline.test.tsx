import { render, screen, within } from '@testing-library/react'
import type { ComponentProps } from 'react'
import { describe, expect, it } from 'vitest'

import type { Antardasha, DashaPeriod, Mahadasha, VimshottariResponse } from '../../types/dasha.ts'
import DashaTimeline from './DashaTimeline.tsx'

const BIRTH_LOCAL = '2000-01-01T00:00:00+00:00'
const BIRTH_UTC = '2000-01-01T00:00:00Z'
const YEAR_LENGTH_DAYS = 365.25

function period(overrides: Partial<DashaPeriod> & Pick<DashaPeriod, 'path' | 'level'>): DashaPeriod {
  return {
    index: overrides.path[overrides.path.length - 1],
    lord: 'saturn',
    lord_name: 'Saturn',
    lord_sanskrit: 'Shani',
    abbreviation: 'Sa',
    start_utc: '1999-01-01T00:00:00Z',
    end_utc: '2001-01-01T00:00:00Z',
    start_local: '1999-01-01T00:00:00+00:00',
    end_local: '2001-01-01T00:00:00+00:00',
    duration_years: 2,
    duration_days: 731,
    traditional_duration: { years: 2, months: 0, days: 0 },
    starts_before_birth: false,
    ends_before_birth: false,
    ...overrides,
  }
}

// A single Pratyantardasha that began before birth and continues after it.
const straddlingPd: DashaPeriod = period({
  level: 'pratyantardasha',
  path: [0, 0, 0],
  lord: 'mercury',
  lord_name: 'Mercury',
  lord_sanskrit: 'Budha',
  abbreviation: 'Me',
  start_utc: '1999-10-01T00:00:00Z',
  end_utc: '2000-02-01T00:00:00Z',
  start_local: '1999-10-01T00:00:00+00:00',
  end_local: '2000-02-01T00:00:00+00:00',
  duration_years: 0.33,
  duration_days: 123,
  traditional_duration: { years: 0, months: 4, days: 0 },
  starts_before_birth: true,
  ends_before_birth: false,
})

// The one Antardasha that was already under way at birth.
const straddlingAd: Antardasha = {
  ...period({
    level: 'antardasha',
    path: [0, 0],
    lord: 'mercury',
    lord_name: 'Mercury',
    lord_sanskrit: 'Budha',
    abbreviation: 'Me',
    start_utc: '1999-08-01T00:00:00Z',
    end_utc: '2000-06-01T00:00:00Z',
    start_local: '1999-08-01T00:00:00+00:00',
    end_local: '2000-06-01T00:00:00+00:00',
    duration_years: 0.83,
    duration_days: 305,
    traditional_duration: { years: 0, months: 10, days: 0 },
    starts_before_birth: true,
    ends_before_birth: false,
  }),
  pratyantardashas: [straddlingPd],
}

// A fully-past Antardasha, finished before birth.
const pastAd: Antardasha = {
  ...period({
    level: 'antardasha',
    path: [0, 1],
    lord: 'ketu',
    lord_name: 'Ketu',
    lord_sanskrit: 'Ketu',
    abbreviation: 'Ke',
    start_utc: '1999-01-01T00:00:00Z',
    end_utc: '1999-08-01T00:00:00Z',
    start_local: '1999-01-01T00:00:00+00:00',
    end_local: '1999-08-01T00:00:00+00:00',
    traditional_duration: { years: 0, months: 7, days: 0 },
    starts_before_birth: true,
    ends_before_birth: true,
  }),
  pratyantardashas: null,
}

const birthMahadasha: Mahadasha = {
  ...period({
    level: 'mahadasha',
    path: [0],
    lord: 'saturn',
    lord_name: 'Saturn',
    lord_sanskrit: 'Shani',
    abbreviation: 'Sa',
    start_utc: '1998-01-01T00:00:00Z',
    end_utc: '2003-01-01T00:00:00Z',
    start_local: '1998-01-01T00:00:00+00:00',
    end_local: '2003-01-01T00:00:00+00:00',
    duration_years: 5,
    duration_days: 1826.25,
    traditional_duration: { years: 5, months: 0, days: 0 },
    starts_before_birth: true,
    ends_before_birth: false,
  }),
  is_birth_mahadasha: true,
  antardashas: [pastAd, straddlingAd],
}

const laterMahadasha: Mahadasha = {
  ...period({
    level: 'mahadasha',
    path: [1],
    lord: 'mercury',
    lord_name: 'Mercury',
    lord_sanskrit: 'Budha',
    abbreviation: 'Me',
    start_utc: '2003-01-01T00:00:00Z',
    end_utc: '2020-01-01T00:00:00Z',
    start_local: '2003-01-01T00:00:00+00:00',
    end_local: '2020-01-01T00:00:00+00:00',
    duration_years: 17,
    traditional_duration: { years: 17, months: 0, days: 0 },
  }),
  is_birth_mahadasha: false,
  antardashas: null,
}

const birthBalance: VimshottariResponse['balance'] = {
  lord: 'saturn',
  lord_name: 'Saturn',
  years: 3.5,
  days: 1278.4,
  traditional: { years: 3, months: 6, days: 0 },
  elapsed_before_birth_years: 1.5,
  end_utc: '2003-01-01T00:00:00Z',
  end_local: '2003-01-01T00:00:00+00:00',
}

type TimelineProps = ComponentProps<typeof DashaTimeline>

function timelineElement(overrides: Partial<TimelineProps> = {}) {
  const props: TimelineProps = {
    mahadashas: [birthMahadasha, laterMahadasha],
    birthLocal: BIRTH_LOCAL,
    birthUtc: BIRTH_UTC,
    yearLengthDays: YEAR_LENGTH_DAYS,
    birthBalance,
    activePaths: new Set(),
    expandedMahadashas: new Set([0]),
    onToggleMahadasha: () => {},
    expandedAntardashas: new Set(['0.0']),
    onToggleAntardasha: () => {},
    pratyantardashas: {},
    loadingPratyantardasha: null,
    pratyantardashaError: null,
    ...overrides,
  }
  return <DashaTimeline {...props} />
}

function renderTimeline(overrides: Partial<TimelineProps> = {}) {
  return render(timelineElement(overrides))
}

describe('DashaTimeline', () => {
  it("marks the Antardasha under way at birth as 'Began before birth' with its remaining duration", () => {
    renderTimeline()
    const row = screen.getByText('Mercury', { selector: '.font-medium' }).closest('li')!
    expect(within(row).getByText('Began before birth')).toBeInTheDocument()
    // Full period is 10 months; only ~5 months remained once birth is reached.
    expect(row).toHaveTextContent('0y 5m 0d from birth (full period 0y 10m 0d)')
  })

  it("does not mark a fully-past Antardasha as 'Began before birth'", () => {
    renderTimeline()
    const row = screen.getByText('Ketu', { selector: '.font-medium' }).closest('li')!
    expect(within(row).queryByText('Began before birth')).not.toBeInTheDocument()
    expect(within(row).getByText('(before birth)')).toBeInTheDocument()
    expect(row).toHaveTextContent('0y 7m 0d')
    expect(row).not.toHaveTextContent('from birth')
  })

  it("marks a straddling Pratyantardasha as 'Began before birth' with its remaining duration", () => {
    renderTimeline({ pratyantardashas: { '0.0': [straddlingPd] } })
    const list = screen.getByRole('list', { name: 'Pratyantardasha periods' })
    const row = within(list).getByText('Mercury').closest('li')!
    expect(within(row).getByText('Began before birth')).toBeInTheDocument()
    expect(row).toHaveTextContent('0y 1m 1d from birth (full period 0y 4m 0d)')
  })

  it('labels the birth Mahadasha row with the balance remaining at birth, not its full length', () => {
    renderTimeline()
    const birth = screen.getByRole('button', { name: /saturn.*mahadasha/i })
    expect(birth).toHaveTextContent('1 Jan 2000 – 1 Jan 2003')
    expect(birth).toHaveTextContent('3y 6m 0d remaining at birth')
    expect(birth).not.toHaveTextContent('5 years')
    expect(screen.getByRole('button', { name: /mercury.*mahadasha/i })).toHaveTextContent('17 years')
  })

  it('explains the birth Mahadasha pre-birth note with the full length and the exact remaining balance', () => {
    renderTimeline()
    const note = screen.getByText(/This Mahadasha began before birth/)
    expect(note).toHaveTextContent('5 years')
    expect(note).toHaveTextContent('3 years, 6 months, 0 days')
  })

  it('gives the Pratyantar toggle a target at least 32 CSS pixels tall', () => {
    renderTimeline()
    const toggle = screen.getByRole('button', { name: /pratyantardasha periods of mercury/i })
    expect(toggle.className).toMatch(/\bmin-h-8\b/)
  })

  it("keeps a Mahadasha's aria-controls panel in the document (hidden, not removed) while collapsed", () => {
    renderTimeline({ expandedMahadashas: new Set() })
    const toggle = screen.getByRole('button', { name: /saturn.*mahadasha/i })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    const panelId = toggle.getAttribute('aria-controls')!
    const panel = document.getElementById(panelId)
    expect(panel).not.toBeNull()
    expect(panel).toHaveAttribute('hidden')
    // Its content (the Antardasha list) is not mounted while collapsed.
    expect(screen.queryByRole('list', { name: /antardasha periods of saturn/i })).not.toBeInTheDocument()
  })

  it("keeps an Antardasha's aria-controls panel in the document (hidden, not removed) while collapsed", () => {
    renderTimeline({ expandedAntardashas: new Set() })
    const toggle = screen.getByRole('button', { name: /show pratyantardasha periods of mercury antardasha/i })
    const panelId = toggle.getAttribute('aria-controls')!
    const panel = document.getElementById(panelId)
    expect(panel).not.toBeNull()
    expect(panel).toHaveAttribute('hidden')
  })

  it('keeps the same panel id, now visible, once a collapsed Antardasha becomes expanded', () => {
    const { rerender } = renderTimeline({ expandedAntardashas: new Set() })
    const collapsedToggle = screen.getByRole('button', { name: /show pratyantardasha periods of mercury antardasha/i })
    const panelId = collapsedToggle.getAttribute('aria-controls')
    expect(document.getElementById(panelId!)).toHaveAttribute('hidden')

    rerender(timelineElement({ expandedAntardashas: new Set(['0.0']) }))
    const expandedToggle = screen.getByRole('button', { name: /hide pratyantardasha periods of mercury antardasha/i })
    expect(expandedToggle.getAttribute('aria-controls')).toBe(panelId)
    expect(document.getElementById(panelId!)).not.toHaveAttribute('hidden')
  })
})
