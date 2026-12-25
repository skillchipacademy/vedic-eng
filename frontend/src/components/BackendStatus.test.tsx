import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import BackendStatus from './BackendStatus.tsx'

describe('BackendStatus', () => {
  it('shows connection details when the backend is healthy', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          status: 'ok',
          service: 'Vedic Astro',
          version: '0.1.0',
          api_version: 'v1',
          environment: 'development',
          timestamp: '2026-01-01T00:00:00+00:00',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(<BackendStatus />)

    expect(screen.getByText(/checking connection/i)).toBeInTheDocument()
    expect(await screen.findByText('Connected')).toBeInTheDocument()
    expect(screen.getByText('development')).toBeInTheDocument()
  })

  it('shows an offline message when the backend is unreachable', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))

    render(<BackendStatus />)

    expect(await screen.findByText(/not connected/i)).toBeInTheDocument()
    expect(screen.getByText(/unable to reach the server/i)).toBeInTheDocument()
  })
})
