import { describe, expect, it, vi } from 'vitest'

import kundliFixture from '../test/fixtures/kundli-1947.json'
import type { KundliResponse } from '../types/kundli.ts'
import { chartFactsFrom, fetchInterpretation } from './interpretation.ts'

const kundli = kundliFixture as unknown as KundliResponse

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

describe('chartFactsFrom', () => {
  it('builds chart facts from an existing Kundli response without recalculating anything', () => {
    const chart = chartFactsFrom(kundli)
    expect(chart).toEqual({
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
    })
  })

  it('never includes birth date, time or location fields', () => {
    const chart = chartFactsFrom(kundli)
    expect(chart).not.toHaveProperty('birth_date')
    expect(chart).not.toHaveProperty('latitude')
    expect(chart).not.toHaveProperty('name')
  })
})

describe('fetchInterpretation', () => {
  it('posts the chart and defaults to all four supported sections', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(json({ sections: [] }))
    const chart = chartFactsFrom(kundli)

    await fetchInterpretation(chart)

    const [url, init] = fetchSpy.mock.calls[0]
    expect(url).toBe('/api/v1/interpretation/kundli')
    expect(JSON.parse(init!.body as string)).toEqual({
      chart,
      sections: ['lagna', 'houses', 'moon_sign', 'nakshatra'],
    })
  })

  it('accepts an explicit subset of sections', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(json({ sections: [] }))
    const chart = chartFactsFrom(kundli)

    await fetchInterpretation(chart, ['lagna'])

    const body = JSON.parse(fetchSpy.mock.calls[0][1]!.body as string)
    expect(body.sections).toEqual(['lagna'])
  })
})
