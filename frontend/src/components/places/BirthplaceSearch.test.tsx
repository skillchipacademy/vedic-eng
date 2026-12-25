import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { PlaceMatch } from '../../types/places.ts'
import BirthplaceSearch from './BirthplaceSearch.tsx'

const ATTRIBUTION = {
  name: 'GeoNames',
  license: 'CC BY 4.0',
  license_url: 'https://creativecommons.org/licenses/by/4.0/',
}

const MYSURU: PlaceMatch = {
  geoname_id: 1262321,
  name: 'Mysuru',
  matched_name: 'Mysuru',
  matched_kind: 'primary',
  match: 'exact',
  country_code: 'IN',
  country_name: 'India',
  admin1_code: '19',
  admin1_name: 'Karnataka',
  latitude: 12.29791,
  longitude: 76.63925,
  timezone: 'Asia/Kolkata',
  population: 920550,
}

const BENGALURU: PlaceMatch = {
  geoname_id: 1277333,
  name: 'Bengaluru',
  matched_name: 'Bangalore',
  matched_kind: 'alternate',
  match: 'exact',
  country_code: 'IN',
  country_name: 'India',
  admin1_code: '19',
  admin1_name: 'Karnataka',
  latitude: 12.97194,
  longitude: 77.59369,
  timezone: 'Asia/Kolkata',
  population: 8495492,
}

const MUMBAI: PlaceMatch = {
  geoname_id: 1275339,
  name: 'Mumbai',
  matched_name: 'Bombay',
  matched_kind: 'alternate',
  match: 'exact',
  country_code: 'IN',
  country_name: 'India',
  admin1_code: '16',
  admin1_name: 'Maharashtra',
  latitude: 19.07283,
  longitude: 72.88261,
  timezone: 'Asia/Kolkata',
  population: 12691836,
}

const HYDERABAD_IN: PlaceMatch = {
  geoname_id: 1269843,
  name: 'Hyderabad',
  matched_name: 'Hyderabad',
  matched_kind: 'primary',
  match: 'exact',
  country_code: 'IN',
  country_name: 'India',
  admin1_code: '40',
  admin1_name: 'Telangana',
  latitude: 17.38405,
  longitude: 78.45636,
  timezone: 'Asia/Kolkata',
  population: 6993262,
}

const HYDERABAD_PK: PlaceMatch = {
  geoname_id: 1176734,
  name: 'Hyderabad',
  matched_name: 'Hyderabad',
  matched_kind: 'primary',
  match: 'exact',
  country_code: 'PK',
  country_name: 'Pakistan',
  admin1_code: '05',
  admin1_name: 'Sindh',
  latitude: 25.39689,
  longitude: 68.37718,
  timezone: 'Asia/Karachi',
  population: 1921275,
}

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

function resultsResponse(results: PlaceMatch[]) {
  return json({ query: 'q', limit: 8, results, attribution: ATTRIBUTION })
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
})

function typeQuery(value: string) {
  fireEvent.change(screen.getByRole('combobox'), { target: { value } })
}

async function advanceTimers(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms)
  })
}

async function advanceDebounce() {
  await advanceTimers(300)
}

describe('BirthplaceSearch', () => {
  it('does not search below the two-character minimum', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch')
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('M')
    await advanceDebounce()

    expect(fetchSpy).not.toHaveBeenCalled()
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
  })

  it('waits roughly 300ms after the last keystroke before searching', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU]))
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('My')
    await advanceTimers(299)
    expect(fetchSpy).not.toHaveBeenCalled()

    await advanceTimers(1)
    expect(fetchSpy).toHaveBeenCalledTimes(1)
  })

  it('restarts the debounce on every keystroke and only searches once for the final value', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU]))
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('My')
    await advanceTimers(200)
    typeQuery('Mys')
    await advanceTimers(200)
    typeQuery('Mysu')
    await advanceDebounce()

    expect(fetchSpy).toHaveBeenCalledTimes(1)
    expect(String(fetchSpy.mock.calls[0][0])).toContain('q=Mysu')
  })

  it('shows a loading indicator while the request is in flight', async () => {
    let resolveFetch: (response: Response) => void = () => {}
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      () => new Promise((resolve) => { resolveFetch = resolve }),
    )
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Mysuru')
    await advanceDebounce()

    expect(screen.getByRole('status')).toHaveTextContent(/searching/i)

    resolveFetch(resultsResponse([MYSURU]))
    await advanceTimers(0)
    expect(screen.getByRole('listbox')).toBeInTheDocument()
  })

  it('cancels an outdated request when the query changes before it resolves', async () => {
    const firstController = new AbortController()
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation((_url, init) => {
      const signal = (init as RequestInit)?.signal as AbortSignal
      signal.addEventListener('abort', () => firstController.abort())
      return new Promise(() => {}) // never resolves; we only check whether it was aborted
    })
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Mysuru')
    await advanceDebounce()
    const firstSignal = (fetchSpy.mock.calls[0][1] as RequestInit).signal as AbortSignal
    expect(firstSignal.aborted).toBe(false)

    typeQuery('Mysuru2')
    await advanceDebounce()

    expect(firstSignal.aborted).toBe(true)
  })

  it('cancels the in-flight request when unmounted', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise(() => {}))
    const { unmount } = render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Mysuru')
    await advanceDebounce()
    const signal = (fetchSpy.mock.calls[0][1] as RequestInit).signal as AbortSignal

    unmount()
    expect(signal.aborted).toBe(true)
  })

  it('shows an error message when the API is unavailable, distinct from no-results', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      json(
        { error: { code: 'places_unavailable', message: 'Place search is not available right now.' } },
        503,
      ),
    )
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Mysuru')
    await advanceDebounce()

    const alert = screen.getByRole('alert')
    expect(alert).toHaveTextContent('Place search is not available right now.')
    expect(screen.queryByText(/no places found/i)).not.toBeInTheDocument()
  })

  it('shows a no-results message distinct from the error message', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([]))
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Nowhereville')
    await advanceDebounce()

    expect(screen.getByText(/no places found/i)).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('shows duplicate city names from different countries distinctly', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([HYDERABAD_IN, HYDERABAD_PK]))
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Hyderabad')
    await advanceDebounce()

    const options = screen.getAllByRole('option')
    expect(options).toHaveLength(2)
    expect(options[0]).toHaveTextContent('Hyderabad, Telangana, India')
    expect(options[1]).toHaveTextContent('Hyderabad, Sindh, Pakistan')
  })

  it('shows the matched historical name when a result was found by an alternate name', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MUMBAI]))
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Bombay')
    await advanceDebounce()

    const option = screen.getByRole('option')
    expect(option).toHaveTextContent('Mumbai, Maharashtra, India')
    expect(option).toHaveTextContent(/matched historical name .Bombay./i)
  })

  it('does not show a historical-name note for a primary-name match', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU]))
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Mysuru')
    await advanceDebounce()

    const option = screen.getByRole('option')
    expect(option).not.toHaveTextContent(/matched historical name/i)
  })

  it('selects a result by clicking it, and calls onSelect with the full match', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([BENGALURU]))
    const onSelect = vi.fn()
    render(<BirthplaceSearch onSelect={onSelect} />)

    typeQuery('Bangalore')
    await advanceDebounce()

    fireEvent.click(screen.getByRole('option'))

    expect(onSelect).toHaveBeenCalledTimes(1)
    expect(onSelect).toHaveBeenCalledWith(BENGALURU)
    expect(screen.getByRole('combobox')).toHaveValue('Bengaluru, Karnataka, India')
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()

    await advanceDebounce()
    expect(fetchSpy).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
    expect(screen.queryByText(/no places found/i)).not.toBeInTheDocument()
  })

  it('selects a result with the keyboard: ArrowDown then Enter', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([HYDERABAD_IN, HYDERABAD_PK]))
    const onSelect = vi.fn()
    render(<BirthplaceSearch onSelect={onSelect} />)

    typeQuery('Hyderabad')
    await advanceDebounce()
    screen.getAllByRole('option')

    const input = screen.getByRole('combobox')
    fireEvent.keyDown(input, { key: 'ArrowDown' })
    fireEvent.keyDown(input, { key: 'ArrowDown' })
    fireEvent.keyDown(input, { key: 'Enter' })

    expect(onSelect).toHaveBeenCalledTimes(1)
    expect(onSelect).toHaveBeenCalledWith(HYDERABAD_PK)
  })

  it('wraps ArrowUp from the first option to the last', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([HYDERABAD_IN, HYDERABAD_PK]))
    const onSelect = vi.fn()
    render(<BirthplaceSearch onSelect={onSelect} />)

    typeQuery('Hyderabad')
    await advanceDebounce()
    screen.getAllByRole('option')

    const input = screen.getByRole('combobox')
    fireEvent.keyDown(input, { key: 'ArrowUp' })
    fireEvent.keyDown(input, { key: 'Enter' })

    expect(onSelect).toHaveBeenCalledWith(HYDERABAD_PK)
  })

  it('never selects a place automatically, even with a single exact match', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU]))
    const onSelect = vi.fn()
    render(<BirthplaceSearch onSelect={onSelect} />)

    typeQuery('Mysuru')
    await advanceDebounce()
    screen.getByRole('option')

    expect(onSelect).not.toHaveBeenCalled()
  })

  it('Escape closes the dropdown without selecting or clearing the typed text', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU]))
    const onSelect = vi.fn()
    render(<BirthplaceSearch onSelect={onSelect} />)

    typeQuery('Mysuru')
    await advanceDebounce()
    screen.getByRole('option')

    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Escape' })

    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
    expect(screen.getByRole('combobox')).toHaveValue('Mysuru')
    expect(onSelect).not.toHaveBeenCalled()
  })

  it('exposes accessible combobox/listbox semantics', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU, BENGALURU]))
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    const input = screen.getByRole('combobox')
    expect(input).toHaveAttribute('aria-expanded', 'false')

    typeQuery('mys')
    await advanceDebounce()

    const listbox = screen.getByRole('listbox')
    expect(input).toHaveAttribute('aria-expanded', 'true')
    expect(input).toHaveAttribute('aria-controls', listbox.id)
    expect(input).toHaveAttribute('aria-autocomplete', 'list')

    const options = screen.getAllByRole('option')
    expect(options).toHaveLength(2)
    expect(options[0]).not.toHaveAttribute('aria-activedescendant')
    expect(input).not.toHaveAttribute('aria-activedescendant')

    fireEvent.keyDown(input, { key: 'ArrowDown' })
    expect(input).toHaveAttribute('aria-activedescendant', options[0].id)
    expect(options[0]).toHaveAttribute('aria-selected', 'true')
    expect(options[1]).toHaveAttribute('aria-selected', 'false')
  })

  it('shows GeoNames attribution with the results', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU]))
    render(<BirthplaceSearch onSelect={vi.fn()} />)

    typeQuery('Mysuru')
    await advanceDebounce()
    screen.getByRole('option')

    expect(screen.getByText(/CC BY 4\.0/)).toBeInTheDocument()
    const credit = screen.getByRole('link', { name: 'GeoNames' })
    expect(credit).toHaveAttribute('href', 'https://creativecommons.org/licenses/by/4.0/')
    expect(credit.className).toMatch(/\bmin-h-8\b/)
  })

  it('accepts touch selection the same way as a click', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU]))
    const onSelect = vi.fn()
    render(<BirthplaceSearch onSelect={onSelect} />)

    typeQuery('Mysuru')
    await advanceDebounce()
    const option = screen.getByRole('option')

    fireEvent.touchStart(option)
    fireEvent.click(option)

    expect(onSelect).toHaveBeenCalledWith(MYSURU)
  })

  it('does not select or submit when Enter is pressed with nothing highlighted', async () => {
    const onSelect = vi.fn()
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(resultsResponse([MYSURU]))
    render(<BirthplaceSearch onSelect={onSelect} />)

    typeQuery('Mysuru')
    await advanceDebounce()
    screen.getByRole('option')

    // fireEvent returns false when the handler cancels the browser's default,
    // which would otherwise submit a parent form.
    expect(fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Enter' })).toBe(false)
    expect(onSelect).not.toHaveBeenCalled()
  })

  it('clears the query when resetSignal changes, without clearing it on the initial value', async () => {
    const { rerender } = render(<BirthplaceSearch onSelect={vi.fn()} resetSignal={0} />)
    typeQuery('Mysuru')
    expect(screen.getByRole('combobox')).toHaveValue('Mysuru')

    rerender(<BirthplaceSearch onSelect={vi.fn()} resetSignal={0} />)
    expect(screen.getByRole('combobox')).toHaveValue('Mysuru')

    rerender(<BirthplaceSearch onSelect={vi.fn()} resetSignal={1} />)
    expect(screen.getByRole('combobox')).toHaveValue('')
  })
})
