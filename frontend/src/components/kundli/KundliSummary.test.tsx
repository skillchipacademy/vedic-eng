import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import fixture from '../../test/fixtures/kundli-1947.json'
import type { KundliResponse } from '../../types/kundli.ts'
import KundliSummary from './KundliSummary.tsx'

const kundli = fixture as KundliResponse

describe('KundliSummary', () => {
  it('gives the Lagna card the strongest visual emphasis', () => {
    render(<KundliSummary kundli={kundli} />)

    const lagnaCard = screen.getByText('Lagna (Ascendant)').closest('div')!
    const moonCard = screen.getByText('Moon sign (Rashi)').closest('div')!
    expect(lagnaCard.className).toMatch(/border-2/)
    expect(lagnaCard.className).toMatch(/border-gold-400/)
    expect(moonCard.className).not.toMatch(/border-2/)
  })

  it('shows Lagna, Moon sign and Nakshatra values from the backend response', () => {
    render(<KundliSummary kundli={kundli} />)
    expect(screen.getByText('Lagna (Ascendant)').closest('div')).toHaveTextContent('Taurus')
    expect(screen.getByText('Moon sign (Rashi)').closest('div')).toHaveTextContent('Cancer')
    expect(screen.getByText('Birth Nakshatra').closest('div')).toHaveTextContent('Pushya')
  })

  it('keeps secondary calculation details available but visually de-emphasized behind a toggle', () => {
    render(<KundliSummary kundli={kundli} />)
    expect(screen.getByText('Calculation details').closest('summary')).toBeInTheDocument()
    expect(screen.getByText(/lahiri/i)).toBeInTheDocument()
  })
})
