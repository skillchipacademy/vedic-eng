import { describe, expect, it, vi } from 'vitest'

import { DEFAULT_RESULT_LIMIT, MAX_QUERY_LENGTH, MIN_QUERY_LENGTH, searchPlaces } from './places.ts'

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

describe('searchPlaces', () => {
  it('requests the search endpoint with the query and default limit', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      json({ query: 'Mumbai', limit: 8, results: [], attribution: { name: 'GeoNames', license: 'CC BY 4.0', license_url: 'https://creativecommons.org/licenses/by/4.0/' } }),
    )

    await searchPlaces('Mumbai')

    const [url] = fetchSpy.mock.calls[0]
    expect(String(url)).toBe('/api/v1/places/search?q=Mumbai&limit=8')
  })

  it('accepts an explicit limit', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      json({ query: 'Mumbai', limit: 3, results: [], attribution: { name: 'GeoNames', license: 'CC BY 4.0', license_url: '' } }),
    )

    await searchPlaces('Mumbai', 3)

    const [url] = fetchSpy.mock.calls[0]
    expect(String(url)).toContain('limit=3')
  })

  it('exposes the same bounds the backend enforces', () => {
    expect(MIN_QUERY_LENGTH).toBe(2)
    expect(MAX_QUERY_LENGTH).toBe(100)
    expect(DEFAULT_RESULT_LIMIT).toBe(8)
  })
})
