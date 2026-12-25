import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import fixture from '../../test/fixtures/kundli-1947.json'
import type { KundliResponse } from '../../types/kundli.ts'
import PlanetTable from './PlanetTable.tsx'

const kundli = fixture as KundliResponse

describe('PlanetTable', () => {
  it('renders a horizontally scrollable region that does not force page overflow', () => {
    render(<PlanetTable lagna={kundli.lagna} planets={kundli.planets} />)

    const scrollRegion = screen.getByRole('group', { name: /scrollable horizontally/i })
    expect(scrollRegion.className).toMatch(/overflow-x-auto/)
    // The table itself may be wider than the viewport; the wrapper, not the
    // page, is what scrolls.
    const table = within(scrollRegion).getByRole('table')
    expect(scrollRegion).toContainElement(table)
  })

  it('shows a clear sideways-scroll hint, hidden from the sm breakpoint up', () => {
    render(<PlanetTable lagna={kundli.lagna} planets={kundli.planets} />)
    const hint = screen.getByText(/scroll sideways to see nakshatra, house and retrograde/i)
    expect(hint.className).toMatch(/\bsm:hidden\b/)
    expect(hint).not.toHaveAttribute('aria-hidden')
  })

  it('renders Lagna plus all nine planets with a visually distinct Lagna row', () => {
    render(<PlanetTable lagna={kundli.lagna} planets={kundli.planets} />)

    const table = screen.getByRole('table')
    const rows = within(table).getAllByRole('row')
    expect(rows).toHaveLength(1 + 1 + 9) // header + Lagna + 9 planetary bodies

    const lagnaRow = rows[1]
    expect(lagnaRow).toHaveTextContent('Lagna')
    expect(lagnaRow.className).toMatch(/bg-gold-500\/10/)
  })

  it('keeps the body/name column visible while scrolling horizontally (sticky)', () => {
    render(<PlanetTable lagna={kundli.lagna} planets={kundli.planets} />)
    const bodyHeader = screen.getByRole('columnheader', { name: 'Body' })
    expect(bodyHeader.className).toMatch(/sticky/)
  })

  it('lets keyboard users focus the scrollable region and shows a visible focus indicator', () => {
    render(<PlanetTable lagna={kundli.lagna} planets={kundli.planets} />)
    const scrollRegion = screen.getByRole('group', { name: /scrollable horizontally/i })
    expect(scrollRegion).toHaveAttribute('tabindex', '0')
    expect(scrollRegion.className).toMatch(/focus-visible:ring-2/)
  })
})
