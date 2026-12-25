import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import interpretationFixture from '../../test/fixtures/interpretation-1947.json'
import type { ChartFacts, InterpretationItem, InterpretationResponse } from '../../types/interpretation.ts'
import InterpretationCard, { interpretationHeading } from './InterpretationCard.tsx'
import InterpretationPanel, { BETA_PREVIEW_NOTICE } from './InterpretationPanel.tsx'

const CHART: ChartFacts = {
  lagna_sign: 2,
  moon_sign: 4,
  birth_nakshatra: 8,
  planets: [
    { id: 'sun', sign: 4, house: 3 },
    { id: 'moon', sign: 4, house: 3 },
    { id: 'mars', sign: 3, house: 2 },
    { id: 'mercury', sign: 4, house: 3 },
    { id: 'jupiter', sign: 7, house: 6 },
    { id: 'venus', sign: 4, house: 3 },
    { id: 'saturn', sign: 4, house: 3 },
    { id: 'rahu', sign: 2, house: 1 },
    { id: 'ketu', sign: 8, house: 7 },
  ],
}

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

const fixture = interpretationFixture as unknown as InterpretationResponse

describe('interpretationHeading', () => {
  it('removes printed-edition notes from headings and leaves other titles unchanged', () => {
    expect(interpretationHeading("Birth Nakshatra: Vishakha (printed 'Visakha' in 1885)")).toBe(
      'Birth Nakshatra: Vishakha',
    )
    expect(interpretationHeading("Moon in Sagittarius (Dhanu) (printed 'Sagittari' in 1885)")).toBe(
      'Moon in Sagittarius (Dhanu)',
    )
    expect(interpretationHeading('Lagna in Taurus (Vrishabha)')).toBe('Lagna in Taurus (Vrishabha)')
  })

  it('shows the cleaned heading while keeping the interpretation text', () => {
    const item: InterpretationItem = {
      rule_id: 'nakshatra.vishakha',
      rule_version: 1,
      status: 'unverified',
      fact: { kind: 'calculated', text: 'Birth Nakshatra is Vishakha (#16).' },
      interpretation: {
        kind: 'traditional_jyotish',
        title: "Birth Nakshatra: Vishakha (printed 'Visakha' in 1885)",
        text: "A birth Moon in Vishakha (printed as 'Visakha' in the 1885 edition) is traditionally associated with clear speech.",
        themes: [],
      },
      caveats: [],
      sources: [],
    }
    render(<InterpretationCard item={item} />)
    expect(screen.getByRole('heading', { name: 'Birth Nakshatra: Vishakha' })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: /printed/i })).not.toBeInTheDocument()
    expect(screen.getByText(/printed as 'Visakha'/)).toBeInTheDocument()
  })
})

describe('InterpretationPanel', () => {
  it('shows a loading state, then the Lagna interpretation by default with calculated fact and status', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json(fixture))
    render(<InterpretationPanel chart={CHART} />)

    expect(screen.getByText(/loading traditional interpretations/i)).toBeInTheDocument()

    expect(await screen.findByText('Lagna in Taurus (Vrishabha)')).toBeInTheDocument()
    expect(screen.getByText('Lagna (ascendant) is Taurus (Vrishabha).')).toBeInTheDocument()
    expect(screen.getAllByText('Unverified').length).toBeGreaterThan(0)
    expect(screen.queryByText(/loading traditional interpretations/i)).not.toBeInTheDocument()
  })

  it('separates the calculated fact from the traditional interpretation text', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json(fixture))
    render(<InterpretationPanel chart={CHART} />)

    await screen.findByText('Lagna in Taurus (Vrishabha)')
    expect(screen.getByText('Calculated fact')).toBeInTheDocument()
    expect(screen.getByText(/traditional interpretation \(not independently verified\)/i)).toBeInTheDocument()
  })

  it('shows caveats and source references, including the scan link', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json(fixture))
    render(<InterpretationPanel chart={CHART} />)

    await screen.findByText('Lagna in Taurus (Vrishabha)')
    fireEvent.click(screen.getByText('Caveats'))
    expect(screen.getByText(/this reading is not an independent lagna verse/i)).toBeInTheDocument()

    fireEvent.click(screen.getByText(/source references/i))
    const links = screen.getAllByRole('link', { name: /view source scan/i })
    expect(links.map((link) => link.getAttribute('href'))).toContain(
      'https://archive.org/details/b2488442x/page/n212/mode/1up',
    )
    expect(links[0].className).toMatch(/\bmin-h-8\b/)
  })

  it('switches tabs and shows all 12 house interpretations', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json(fixture))
    render(<InterpretationPanel chart={CHART} />)

    await screen.findByText('Lagna in Taurus (Vrishabha)')
    const housesTab = screen.getByRole('tab', { name: /houses/i })
    expect(housesTab).toHaveTextContent('(12)')
    fireEvent.click(housesTab)

    expect(await screen.findByText('House 1: Self and body')).toBeInTheDocument()
    expect(screen.getByText('House 1 falls in Taurus, occupied by Rahu.')).toBeInTheDocument()
    expect(screen.getByText('House 12: Loss and liberation')).toBeInTheDocument()
  })

  it('shows an error state when the request fails, without crashing', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    render(<InterpretationPanel chart={CHART} />)

    expect(await screen.findByRole('alert')).toHaveTextContent(/unable to reach the server/i)
  })

  it('shows a per-category empty state when one section has no interpretations, and the omitted count', async () => {
    const partial: InterpretationResponse = {
      ...fixture,
      sections: fixture.sections.map((section) => (section.id === 'moon_sign' ? { ...section, items: [] } : section)),
      omitted: { unverified_rules: 1 },
    }
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json(partial))
    render(<InterpretationPanel chart={CHART} />)

    await screen.findByText('Lagna in Taurus (Vrishabha)')
    expect(screen.getByText(/1 interpretation omitted, pending independent source verification/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('tab', { name: /moon sign/i }))
    expect(
      await screen.findByText(/this category has no interpretation available right now/i),
    ).toBeInTheDocument()
  })

  it('shows an overall empty state when every section is empty, as in production with no verified rules', async () => {
    const empty: InterpretationResponse = {
      ...fixture,
      sections: fixture.sections.map((section) => ({ ...section, items: [] })),
      omitted: { unverified_rules: 15 },
      disclaimer:
        "Only interpretations that have been verified against their cited classical source by a qualified human reviewer, in a category with no gaps, are shown.",
    }
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json(empty))
    render(<InterpretationPanel chart={CHART} />)

    expect(
      await screen.findByText(/no interpretations are available for this chart yet/i),
    ).toBeInTheDocument()
    expect(screen.getByText(/15 interpretations omitted, pending independent source verification/i)).toBeInTheDocument()
    const within_ = within(screen.getByRole('tabpanel'))
    expect(within_.queryByText('Lagna in Taurus (Vrishabha)')).not.toBeInTheDocument()
    expect(screen.queryByText(BETA_PREVIEW_NOTICE)).not.toBeInTheDocument()
  })

  it('shows the beta preview notice when preliminary interpretations are present, keeping badges and tabs', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json(fixture))
    render(<InterpretationPanel chart={CHART} />)

    await screen.findByText('Lagna in Taurus (Vrishabha)')
    expect(BETA_PREVIEW_NOTICE).toBe(
      'Beta preview — These traditional interpretations have not yet been independently verified.',
    )
    expect(screen.getByRole('note')).toHaveTextContent(BETA_PREVIEW_NOTICE)
    expect(screen.getAllByText('Unverified').length).toBeGreaterThan(0)
    expect(screen.getAllByRole('tab').map((tab) => tab.textContent?.replace(/\s*\(\d+\)$/, ''))).toEqual([
      'Lagna',
      'Houses',
      'Moon sign',
      'Nakshatra',
    ])
  })

  it('does not show the beta preview notice when every interpretation is verified', async () => {
    const verified: InterpretationResponse = {
      ...fixture,
      sections: fixture.sections.map((section) => ({
        ...section,
        items: section.items.map((item) => ({ ...item, status: 'verified' as const })),
      })),
    }
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json(verified))
    render(<InterpretationPanel chart={CHART} />)

    await screen.findByText('Lagna in Taurus (Vrishabha)')
    expect(screen.queryByText(BETA_PREVIEW_NOTICE)).not.toBeInTheDocument()
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })

  it('does not show the beta preview notice while loading or after an error', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    render(<InterpretationPanel chart={CHART} />)

    expect(screen.queryByText(BETA_PREVIEW_NOTICE)).not.toBeInTheDocument()
    await screen.findByRole('alert')
    expect(screen.queryByText(BETA_PREVIEW_NOTICE)).not.toBeInTheDocument()
  })
})
