import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import fixture from '../../test/fixtures/kundli-1947.json'
import type { HousePlacement, KundliResponse } from '../../types/kundli.ts'
import NorthIndianChart from './NorthIndianChart.tsx'

const kundli = fixture as KundliResponse

function houseGroup(container: HTMLElement, n: number) {
  const group = container.querySelector(`[data-house="${n}"]`)
  if (!group) throw new Error(`house ${n} not rendered`)
  return group
}

describe('NorthIndianChart', () => {
  it('renders twelve houses with signs rotated from the Lagna', () => {
    const { container } = render(<NorthIndianChart houses={kundli.houses} planets={kundli.planets} />)

    expect(container.querySelectorAll('[data-house]')).toHaveLength(12)
    // Fixture (backend output) has Taurus Lagna: house 1 = sign 2, house 12 = sign 1.
    expect(houseGroup(container, 1).getAttribute('data-sign')).toBe('2')
    expect(houseGroup(container, 12).getAttribute('data-sign')).toBe('1')
  })

  it('places planet abbreviations in the houses given by the backend', () => {
    const { container } = render(<NorthIndianChart houses={kundli.houses} planets={kundli.planets} />)

    for (const house of kundli.houses) {
      const text = houseGroup(container, house.number).textContent ?? ''
      for (const id of house.planets) {
        const abbr = kundli.planets.find((p) => p.id === id)!.abbreviation
        expect(text).toContain(abbr)
      }
    }
    expect(houseGroup(container, 1).textContent).toContain('Asc')
    expect(houseGroup(container, 7).textContent).not.toContain('Asc')
  })

  it('rotates sign numbers for a different Lagna without hardcoded positions', () => {
    const houses: HousePlacement[] = Array.from({ length: 12 }, (_, i) => ({
      number: i + 1,
      sign: { number: ((4 + i) % 12) + 1, name: '', sanskrit: '', hindi: '' },
      planets: [],
    }))
    const { container } = render(<NorthIndianChart houses={houses} planets={[]} />)

    expect(houseGroup(container, 1).getAttribute('data-sign')).toBe('5')
    expect(houseGroup(container, 8).getAttribute('data-sign')).toBe('12')
    expect(houseGroup(container, 9).getAttribute('data-sign')).toBe('1')
  })

  it('has an accessible title naming the Lagna and a description for screen readers', () => {
    const { getByRole, container } = render(
      <NorthIndianChart houses={kundli.houses} planets={kundli.planets} />,
    )
    expect(getByRole('img', { name: /taurus lagna/i })).toBeInTheDocument()
    expect(container.querySelector('svg')?.getAttribute('aria-describedby')).toBe('kundli-chart-desc')
    expect(container.querySelector('#kundli-chart-desc')).not.toBeNull()
  })

  it('scales responsively via viewBox instead of a fixed pixel size', () => {
    const { container } = render(<NorthIndianChart houses={kundli.houses} planets={kundli.planets} />)
    const svg = container.querySelector('svg')!
    expect(svg).toHaveAttribute('viewBox')
    expect(svg).not.toHaveAttribute('width')
    expect(svg).not.toHaveAttribute('height')
    expect(svg.getAttribute('class')).toMatch(/w-full/)
  })

  it('never places two labels of the same house at the same coordinates (no overlap)', () => {
    // 5-planet house (Cancer, house 3 in the 1947 fixture) exercises the densest case.
    const { container } = render(<NorthIndianChart houses={kundli.houses} planets={kundli.planets} />)
    const denseHouse = kundli.houses.find((h) => h.planets.length >= 4)
    expect(denseHouse).toBeDefined()

    const labelTexts = houseGroup(container, denseHouse!.number).querySelectorAll('text')
    // First <text> in each house group is the sign number; skip it.
    const labelPositions = Array.from(labelTexts)
      .slice(1)
      .map((el) => `${el.getAttribute('x')},${el.getAttribute('y')}`)
    expect(labelPositions.length).toBe(denseHouse!.planets.length)
    expect(new Set(labelPositions).size).toBe(labelPositions.length)
  })

  it('distinguishes the Ascendant label from planet labels visually', () => {
    const { container } = render(<NorthIndianChart houses={kundli.houses} planets={kundli.planets} />)
    const house1 = houseGroup(container, 1)
    const ascText = Array.from(house1.querySelectorAll('text')).find((el) => el.textContent === 'Asc')
    expect(ascText?.getAttribute('class')).toMatch(/fill-gold-600/)
    const polygon = house1.querySelector('polygon')
    expect(polygon?.getAttribute('class')).toMatch(/fill-gold-500\/10/)
  })
})
