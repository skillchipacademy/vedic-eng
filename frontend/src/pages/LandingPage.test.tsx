import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import LandingPage from './LandingPage.tsx'

describe('LandingPage', () => {
  it('renders brand, tagline, disclaimer and links to the Kundli generator', () => {
    render(<LandingPage />)

    expect(screen.getByRole('heading', { level: 1, name: 'Vedic Astro' })).toBeInTheDocument()
    expect(screen.getByText('Ancient Wisdom. Modern Intelligence.')).toBeInTheDocument()
    expect(screen.getByText(/not scientifically proven/i)).toBeInTheDocument()
    expect(screen.queryByText(/hindi/i)).not.toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: /system status/i })).not.toBeInTheDocument()
    for (const link of screen.getAllByRole('link', { name: /generate kundli/i })) {
      expect(link).toHaveAttribute('href', '#/kundli')
    }
    expect(screen.getByRole('link', { name: 'Features' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Our approach' })).toBeInTheDocument()
    expect(screen.getAllByText('Available')).toHaveLength(3)
    expect(screen.getByText(/mahadasha, antardasha and pratyantardasha/i)).toBeInTheDocument()
    expect(screen.getAllByText('Coming soon').length).toBeGreaterThan(0)
  })
})
