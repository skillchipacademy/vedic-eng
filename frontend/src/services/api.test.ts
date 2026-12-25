import { describe, expect, it, vi } from 'vitest'

import { ApiError, fetchHealth } from './api.ts'

const healthy = {
  status: 'ok',
  service: 'Vedic Astro',
  version: '0.1.0',
  api_version: 'v1',
  environment: 'development',
  timestamp: '2026-01-01T00:00:00+00:00',
}

function mockFetch(impl: () => Promise<Response>) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(impl)
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('fetchHealth', () => {
  it('calls the versioned health endpoint and returns the payload', async () => {
    const fetchSpy = mockFetch(async () => jsonResponse(healthy))

    await expect(fetchHealth()).resolves.toEqual(healthy)
    expect(fetchSpy).toHaveBeenCalledWith('/api/v1/health', expect.objectContaining({ method: 'GET' }))
  })

  it('surfaces structured API errors', async () => {
    mockFetch(async () => jsonResponse({ error: { code: 'not_found', message: 'Nope' } }, 404))

    await expect(fetchHealth()).rejects.toMatchObject({ status: 404, code: 'not_found', message: 'Nope' })
  })

  it('handles non-JSON error responses', async () => {
    mockFetch(async () => new Response('<html>Bad gateway</html>', { status: 502 }))

    await expect(fetchHealth()).rejects.toMatchObject({ status: 502, code: 'http_error' })
  })

  it('reports network failures', async () => {
    mockFetch(async () => {
      throw new TypeError('Failed to fetch')
    })

    const error = await fetchHealth().catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ code: 'network_error' })
  })

  it('rejects an unhealthy status', async () => {
    mockFetch(async () => jsonResponse({ ...healthy, status: 'degraded' }))

    await expect(fetchHealth()).rejects.toMatchObject({ code: 'unhealthy' })
  })
})
