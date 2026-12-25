import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import dashaFixture from '../../test/fixtures/dasha-1947.json'
import dashaPdFixture from '../../test/fixtures/dasha-1947-pd.json'
import type { KundliRequest } from '../../types/kundli.ts'
import VimshottariDasha from './VimshottariDasha.tsx'

const REQUEST: KundliRequest = {
  name: 'Independence of India',
  birth_date: '1947-08-15',
  birth_time: '00:00',
  latitude: 28.6139,
  longitude: 77.209,
  timezone: 'Asia/Kolkata',
  place_name: 'New Delhi',
  settings: { node_type: 'mean' },
}
const NOW = () => new Date('2026-10-20T06:30:00.000Z')

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

function requestBody(call: unknown[]) {
  return JSON.parse((call[1] as RequestInit).body as string)
}

function mockDasha() {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (_input, init) => {
    const body = JSON.parse(init!.body as string)
    return json(body.dasha?.pratyantardasha_for?.length ? dashaPdFixture : dashaFixture)
  })
}

async function renderDasha() {
  const fetchSpy = mockDasha()
  render(<VimshottariDasha request={REQUEST} now={NOW} />)
  await screen.findByText('Birth Mahadasha')
  return fetchSpy
}

function mahadashaItems() {
  const list = screen.getByRole('list', { name: /mahadasha periods in chronological order/i })
  return within(list).getAllByRole('listitem').filter((li) => li.parentElement === list)
}

describe('VimshottariDasha', () => {
  it('requests the timeline with an explicit evaluation instant and without personal details', async () => {
    const fetchSpy = await renderDasha()
    const [url] = fetchSpy.mock.calls[0]
    const body = requestBody(fetchSpy.mock.calls[0])
    expect(url).toBe('/api/v1/dasha/vimshottari')
    expect(body.dasha).toEqual({ year_convention: 'julian_365_25', evaluation_datetime: '2026-10-20T06:30:00.000Z' })
    expect(body).not.toHaveProperty('name')
    expect(body).not.toHaveProperty('place_name')
  })

  it('lists Mahadashas in chronological order with lords and dates', async () => {
    await renderDasha()
    const items = mahadashaItems()
    expect(items.map((li) => li.getAttribute('data-path'))).toEqual(['0', '1', '2', '3', '4', '5', '6', '7', '8', '9'])
    const lords = items.map((li) => within(li).getAllByRole('button')[0].textContent ?? '')
    expect(lords[0]).toMatch(/^Saturn/)
    expect(lords[1]).toMatch(/^Mercury/)
    expect(lords[6]).toMatch(/^Mars/)
    // Birth Mahadasha is shown from birth; its pre-birth start is explained.
    expect(items[0]).toHaveTextContent('15 Aug 1947 – 10 Sep 1965')
    expect(within(items[0]).getAllByRole('button')[0]).toHaveTextContent('18y 0m 26d remaining at birth')
    expect(within(items[0]).getAllByRole('button')[0]).not.toHaveTextContent('19 years')
    expect(items[0]).toHaveTextContent(/began before birth, on 10 Sep 1946/i)
    expect(items[1]).toHaveTextContent('10 Sep 1965 – 10 Sep 1982')
    expect(items[1]).toHaveTextContent('17 years')
  })

  it('shows the birth Mahadasha and its remaining balance, labelled as traditional notation', async () => {
    await renderDasha()
    const card = screen.getByText('Birth Mahadasha').closest('div')!
    expect(card).toHaveTextContent('Saturn')
    expect(card).toHaveTextContent('traditional notation, 12 × 30-day months')
    expect(card).toHaveTextContent('18 years, 0 months, 26 days')
    // The precise balance (from the API, not recomputed) makes clear this is
    // not an exact civil-calendar duration and names the year convention.
    expect(card).toHaveTextContent('≈ 18.0735 Dasha years (6601.33 days, under the 365.25-day year convention)')
    expect(card).toHaveTextContent('Ends 10 Sep 1965')
    expect(card).toHaveTextContent('Pushya pada 1')
    expect(within(mahadashaItems()[0]).getByText('Birth')).toBeInTheDocument()
  })

  it("explains that the birth Mahadasha's full length exceeds the balance remaining at birth", async () => {
    await renderDasha()
    const note = screen.getByText(/This Mahadasha began before birth/)
    expect(note).toHaveTextContent('19 years')
    expect(note).toHaveTextContent('18 years, 0 months, 26 days')
  })

  it("marks the Antardasha under way at birth as 'Began before birth' with its remaining duration", async () => {
    await renderDasha()
    const saturn = mahadashaItems()[0]
    fireEvent.click(within(saturn).getAllByRole('button')[0])
    const ads = within(saturn).getByRole('list', { name: /antardasha periods of saturn/i })
    const row = within(ads).getAllByRole('listitem')[0]
    expect(row).toHaveTextContent('Began before birth')
    // Full Saturn-Saturn Antardasha is 3y 0m 3d; only the portion from birth onward is 2y 0m 29d.
    expect(row).toHaveTextContent('2y 0m 29d from birth (full period 3y 0m 3d)')
  })

  it('marks the active Mahadasha, Antardasha and Pratyantardasha for the displayed evaluation date', async () => {
    await renderDasha()
    const card = screen.getByText('Active Dasha').closest('div')!
    expect(card).toHaveTextContent('As of 20 Oct 2026, 12:00 (Asia/Kolkata)')
    expect(within(card).getByText('Mahadasha').nextElementSibling).toHaveTextContent('Mars')
    expect(within(card).getByText('Antardasha').nextElementSibling).toHaveTextContent('Rahu')
    expect(within(card).getByText('Pratyantardasha').nextElementSibling).toHaveTextContent('Venus')

    const mars = mahadashaItems()[6]
    expect(mars).toHaveAttribute('aria-current', 'true')
    expect(within(mars).getAllByText('Active').length).toBeGreaterThan(0)
    // The active Mahadasha opens by default with its active Antardasha highlighted.
    expect(within(mars).getAllByRole('button')[0]).toHaveAttribute('aria-expanded', 'true')
    const rahu = mars.querySelector('[data-path="6.1"]')!
    expect(rahu).toHaveAttribute('aria-current', 'true')
    expect(mahadashaItems().filter((li) => li.getAttribute('aria-current') === 'true')).toHaveLength(1)
  })

  it('expands Antardasha periods of any Mahadasha', async () => {
    await renderDasha()
    const saturn = mahadashaItems()[0]
    const toggle = within(saturn).getAllByRole('button')[0]
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    const ads = within(saturn).getByRole('list', { name: /antardasha periods of saturn/i })
    const rows = within(ads).getAllByRole('listitem')
    expect(rows).toHaveLength(9)
    expect(rows[0]).toHaveTextContent(/^Saturn/)
    expect(rows[1]).toHaveTextContent(/^Mercury/)
    // Saturn-Saturn began before birth (0.93 of 3.01 years elapsed), so it is shown from birth.
    expect(rows[0]).toHaveTextContent('15 Aug 1947 – 13 Sep 1949')
    expect(within(ads).queryByText('(before birth)')).not.toBeInTheDocument()
  })

  it('loads Pratyantardasha periods on demand and caches them', async () => {
    const fetchSpy = await renderDasha()
    const toggle = screen.getByRole('button', { name: /show pratyantardasha periods of rahu antardasha/i })
    fireEvent.click(toggle)

    const list = await screen.findByRole('list', { name: 'Pratyantardasha periods' })
    expect(requestBody(fetchSpy.mock.calls.at(-1)!).dasha.pratyantardasha_for).toEqual([
      { mahadasha: 6, antardasha: 1 },
    ])
    const rows = within(list).getAllByRole('listitem')
    expect(rows).toHaveLength(9)
    expect(rows[0]).toHaveTextContent(/^Rahu/)
    expect(list.querySelector('[aria-current="true"]')).toHaveTextContent('Venus')

    const calls = fetchSpy.mock.calls.length
    fireEvent.click(screen.getByRole('button', { name: /hide pratyantardasha periods of rahu antardasha/i }))
    expect(screen.queryByRole('list', { name: 'Pratyantardasha periods' })).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /show pratyantardasha periods of rahu antardasha/i }))
    expect(await screen.findByRole('list', { name: 'Pratyantardasha periods' })).toBeInTheDocument()
    expect(fetchSpy.mock.calls.length).toBe(calls)
  })

  it('explains the selected Dasha-year convention and recalculates when it changes', async () => {
    const fetchSpy = await renderDasha()
    const select = screen.getByLabelText('Dasha-year convention')
    expect(select).toHaveAccessibleDescription(/365\.25 days/)
    expect(select).toHaveAccessibleDescription(/convention rather than a universally correct value/)

    fireEvent.change(select, { target: { value: 'savana_360' } })
    expect(select).toHaveAccessibleDescription(/Savana year of 360 days/)
    await waitFor(() =>
      expect(requestBody(fetchSpy.mock.calls.at(-1)!).dasha.year_convention).toBe('savana_360'),
    )
  })

  it('does not show dates from the previous convention while the newly selected one is still loading', async () => {
    let resolveSavana!: (response: Response) => void
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (_input, init) => {
      const body = JSON.parse((init as RequestInit).body as string)
      if (body.dasha?.year_convention === 'savana_360') {
        return new Promise<Response>((resolve) => {
          resolveSavana = resolve
        })
      }
      return json(dashaFixture)
    })
    render(<VimshottariDasha request={REQUEST} now={NOW} />)
    await screen.findByText('Birth Mahadasha')
    expect(screen.getByText('Ends 10 Sep 1965')).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('Dasha-year convention'), { target: { value: 'savana_360' } })

    // The Julian-convention dates must disappear, not merely dim, while the
    // Savana-convention request is pending; a loading state takes their place.
    await waitFor(() => expect(screen.queryByText('Ends 10 Sep 1965')).not.toBeInTheDocument())
    expect(screen.getByRole('status')).toHaveTextContent(/recalculating/i)
    expect(screen.queryByText('Birth Mahadasha')).not.toBeInTheDocument()

    resolveSavana(
      json({
        ...dashaFixture,
        calculation: { ...dashaFixture.calculation, year_convention: 'savana_360' },
      }),
    )
    await waitFor(() => expect(screen.getByText('Ends 10 Sep 1965')).toBeInTheDocument())
  })

  it('discards a slow, abandoned request for a previous convention instead of letting it overwrite a newer result', async () => {
    let resolveSavana!: (response: Response) => void
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (_input, init) => {
      const body = JSON.parse((init as RequestInit).body as string)
      if (body.dasha?.year_convention === 'savana_360') {
        return new Promise<Response>((resolve) => {
          resolveSavana = resolve
        })
      }
      return json(dashaFixture)
    })
    render(<VimshottariDasha request={REQUEST} now={NOW} />)
    await screen.findByText('Birth Mahadasha')

    const select = screen.getByLabelText('Dasha-year convention')
    fireEvent.change(select, { target: { value: 'savana_360' } }) // issues a request that never resolves yet
    fireEvent.change(select, { target: { value: 'julian_365_25' } }) // switches back before it does

    await waitFor(() => expect(screen.getByText('Ends 10 Sep 1965')).toBeInTheDocument())

    // The abandoned Savana request finally resolves; it must be ignored.
    resolveSavana(
      json({
        ...dashaFixture,
        calculation: { ...dashaFixture.calculation, year_convention: 'savana_360' },
      }),
    )
    await new Promise((resolve) => setTimeout(resolve, 10))
    expect(select).toHaveValue('julian_365_25')
    expect(screen.getByText('Ends 10 Sep 1965')).toBeInTheDocument()
  })

  it('recalculates the active period for a chosen evaluation date', async () => {
    const fetchSpy = await renderDasha()
    const input = screen.getByLabelText('Evaluation date')
    expect(input).toHaveValue('2026-10-20')
    fireEvent.change(input, { target: { value: '2000-01-01' } })
    await waitFor(() =>
      expect(requestBody(fetchSpy.mock.calls.at(-1)!).dasha.evaluation_datetime).toBe(
        new Date(2000, 0, 1, 12).toISOString(),
      ),
    )
  })

  it('reports an error if the timeline cannot be loaded', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    render(<VimshottariDasha request={REQUEST} now={NOW} />)
    expect(await screen.findByRole('alert')).toHaveTextContent(/unable to reach the server/i)
  })

  it('keeps the traditional-framework disclaimer visible', async () => {
    await renderDasha()
    expect(screen.getByText(/not scientifically established predictions/i)).toBeInTheDocument()
  })

  it('gives each Active Dasha period its own line for the lord and for the date range', async () => {
    await renderDasha()
    const card = screen.getByText('Active Dasha').closest('div')!
    const mahadashaValue = within(card).getByText('Mahadasha').nextElementSibling!
    const lordLine = mahadashaValue.querySelector('div:first-child')!
    const dateLine = mahadashaValue.querySelector('div:last-child')!
    expect(lordLine).toHaveTextContent('Mars')
    expect(dateLine).toHaveTextContent('10 Sep 2025 – 10 Sep 2032')
    expect(lordLine).not.toBe(dateLine)
  })

  it('uses stacked rows on small screens and a row layout from the sm breakpoint, without tables', async () => {
    await renderDasha()
    const toggle = within(mahadashaItems()[0]).getAllByRole('button')[0]
    expect(toggle.className).toMatch(/\bflex-col\b/)
    expect(toggle.className).toMatch(/\bsm:flex-row\b/)
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  })
})
