import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import dashaFixture from '../test/fixtures/dasha-1947.json'
import interpretationFixture from '../test/fixtures/interpretation-1947.json'
import fixture from '../test/fixtures/kundli-1947.json'
import KundliPage from './KundliPage.tsx'

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

/**
 * Kundli responses are served in order; Dasha and interpretation requests
 * (both derived from the Kundli result, never recalculated) always get
 * their respective 1947 fixtures.
 */
function mockApi(...kundliResponses: (() => Response | Promise<Response>)[]) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    if (String(input).endsWith('/dasha/vimshottari')) return json(dashaFixture)
    if (String(input).endsWith('/interpretation/kundli')) return json(interpretationFixture)
    const next = kundliResponses.length > 1 ? kundliResponses.shift()! : kundliResponses[0]
    return next()
  })
}

function fillForm() {
  const set = (label: RegExp, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } })
  set(/^name/i, 'Test User')
  set(/date of birth/i, '1947-08-15')
  set(/time of birth/i, '00:00')
  set(/^latitude/i, '28.6139')
  set(/^longitude/i, '77.2090')
  set(/time zone/i, 'Asia/Kolkata')
}

describe('KundliPage', () => {
  it('submits birth details and renders results from the backend response', async () => {
    const fetchSpy = mockApi(() => json(fixture))
    render(<KundliPage />)

    fillForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    expect(await screen.findByRole('heading', { name: /kundli for independence of india/i })).toBeInTheDocument()
    const [url, init] = fetchSpy.mock.calls[0]
    expect(url).toBe('/api/v1/kundli/generate')
    expect(JSON.parse(init!.body as string)).toMatchObject({
      birth_date: '1947-08-15',
      latitude: 28.6139,
      timezone: 'Asia/Kolkata',
    })

    expect(screen.getByRole('img', { name: /taurus lagna/i })).toBeInTheDocument()
    expect(screen.getByText('Moon sign (Rashi)').closest('div')).toHaveTextContent('Cancer')
    expect(screen.getByText('Birth Nakshatra').closest('div')).toHaveTextContent('Pushya')
    const table = screen.getByRole('table')
    expect(within(table).getAllByRole('row')).toHaveLength(11) // header + Lagna + 9 bodies
    expect(screen.getByText(/not scientifically validated/i)).toBeInTheDocument()

    // Layout: the chart legend follows the chart in document order (below it on a normal
    // single-column flow, as required for narrow/medium screens).
    const chartHeading = screen.getByRole('heading', { name: /rashi chart/i })
    const chartSvg = screen.getByRole('img', { name: /taurus lagna/i })
    const legendHeading = screen.getByText('How to read this chart')
    expect(
      chartHeading.compareDocumentPosition(chartSvg) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy()
    expect(
      chartSvg.compareDocumentPosition(legendHeading) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy()
  })

  it('shows the Vimshottari Dasha section below the planetary table without sending the name', async () => {
    const fetchSpy = mockApi(() => json(fixture))
    render(<KundliPage />)

    fillForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    const dashaHeading = await screen.findByRole('heading', { name: 'Vimshottari Dasha' })
    expect(await screen.findByText('Birth Mahadasha')).toBeInTheDocument()
    expect(
      screen.getByRole('table').compareDocumentPosition(dashaHeading) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy()

    const dashaCall = fetchSpy.mock.calls.find(([url]) => String(url).endsWith('/dasha/vimshottari'))!
    const body = JSON.parse(dashaCall[1]!.body as string)
    expect(body).toMatchObject({ birth_date: '1947-08-15', timezone: 'Asia/Kolkata' })
    expect(body).not.toHaveProperty('name')
    expect(body.dasha.year_convention).toBe('julian_365_25')
    expect(body.dasha.evaluation_datetime).toMatch(/Z$/)
  })

  it('requests interpretations from the calculated chart facts, sending no birth details', async () => {
    const fetchSpy = mockApi(() => json(fixture))
    render(<KundliPage />)

    fillForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    const interpretationHeading = await screen.findByRole('heading', { name: 'Traditional interpretation' })
    expect(
      screen.getByRole('table').compareDocumentPosition(interpretationHeading) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy()

    const call = fetchSpy.mock.calls.find(([url]) => String(url).endsWith('/interpretation/kundli'))!
    const body = JSON.parse(call[1]!.body as string)
    expect(body).toEqual({
      chart: {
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
      },
      sections: ['lagna', 'houses', 'moon_sign', 'nakshatra'],
    })
    expect(body).not.toHaveProperty('birth_date')
  })

  it('shows the interpretation panel with status labels, caveats and source references', async () => {
    mockApi(() => json(fixture))
    render(<KundliPage />)

    fillForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    await screen.findByRole('heading', { name: 'Traditional interpretation' })
    expect(await screen.findByText('Lagna in Taurus (Vrishabha)')).toBeInTheDocument()
    expect(screen.getByText('Lagna (ascendant) is Taurus (Vrishabha).')).toBeInTheDocument()
    expect(screen.getAllByText('Unverified').length).toBeGreaterThan(0)
    expect(screen.getAllByText(/not scientifically established/i).length).toBeGreaterThan(0)

    fireEvent.click(screen.getByRole('tab', { name: /houses/i }))
    expect(await screen.findByText('House 1: Self and body')).toBeInTheDocument()
    expect(screen.getByText('House 1 falls in Taurus, occupied by Rahu.')).toBeInTheDocument()
  })

  it('maps server validation errors to fields', async () => {
    mockApi(() =>
      json(
        {
          error: {
            code: 'validation_error',
            message: 'Some fields are invalid.',
            details: [{ field: 'timezone', message: 'Unknown time zone; use an IANA name' }],
          },
        },
        422,
      ),
    )
    render(<KundliPage />)

    fillForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    expect(await screen.findByText('Unknown time zone; use an IANA name')).toBeInTheDocument()
    expect(screen.getByText('Please correct the highlighted fields.')).toBeInTheDocument()
  })

  it('asks the user to resolve an ambiguous local time and resubmits', async () => {
    const fetchSpy = mockApi(
      () =>
        json(
          {
            error: {
              code: 'ambiguous_local_time',
              message: 'This time occurred twice.',
              details: [
                { field: 'ambiguous_time_resolution', option: 'earlier', utc_offset: '-04:00', message: '' },
                { field: 'ambiguous_time_resolution', option: 'later', utc_offset: '-05:00', message: '' },
              ],
            },
          },
          422,
        ),
      () => json(fixture),
    )
    render(<KundliPage />)

    fillForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))
    fireEvent.click(await screen.findByRole('button', { name: /use later occurrence/i }))

    expect(await screen.findByRole('heading', { name: /kundli for/i })).toBeInTheDocument()
    expect(JSON.parse(fetchSpy.mock.calls[1][1]!.body as string).ambiguous_time_resolution).toBe('later')
    await screen.findByText('Birth Mahadasha')
    const dashaCall = fetchSpy.mock.calls.find(([url]) => String(url).endsWith('/dasha/vimshottari'))!
    expect(JSON.parse(dashaCall[1]!.body as string).ambiguous_time_resolution).toBe('later')
  })

  it('clears the previous chart when birth details or the node setting change', async () => {
    mockApi(() => json(fixture))
    render(<KundliPage />)

    fillForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))
    expect(await screen.findByRole('heading', { name: /kundli for independence of india/i })).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText(/date of birth/i), { target: { value: '1950-01-01' } })
    expect(screen.queryByRole('heading', { name: /kundli for/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Vimshottari Dasha' })).not.toBeInTheDocument()

    fireEvent.change(screen.getByLabelText(/date of birth/i), { target: { value: '1947-08-15' } })
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))
    expect(await screen.findByRole('heading', { name: /kundli for independence of india/i })).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText(/rahu \/ ketu/i), { target: { value: 'true' } })
    expect(screen.queryByRole('heading', { name: /kundli for/i })).not.toBeInTheDocument()
  })

  it('shows a network error message', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    render(<KundliPage />)

    fillForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    expect(await screen.findByText(/unable to reach the server/i)).toBeInTheDocument()
  })
})
