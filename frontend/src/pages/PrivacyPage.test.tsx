import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import PrivacyPage from './PrivacyPage.tsx'

describe('PrivacyPage', () => {
  it('renders the heading and accurately describes birth-detail handling', () => {
    render(<PrivacyPage />)

    expect(screen.getByRole('heading', { level: 1, name: 'Privacy Notice' })).toBeInTheDocument()
    expect(screen.getByText(/birth date, birth time, and birthplace/i)).toBeInTheDocument()
    expect(screen.getByText(/has no database and does not\s+write birth details to disk/i)).toBeInTheDocument()
    expect(screen.getByText(/never receives your birth date,\s+time or location/i)).toBeInTheDocument()
  })

  it('discloses the offline place search and that no external geocoding service is used', () => {
    render(<PrivacyPage />)

    expect(screen.getByText(/local, offline copy of the GeoNames place database/i)).toBeInTheDocument()
    expect(screen.getByText(/never sent to Google, any mapping provider/i)).toBeInTheDocument()
  })

  it('describes server-side logging without claiming nothing is ever logged', () => {
    render(<PrivacyPage />)

    expect(screen.getByText(/logs only the type of an unexpected error/i)).toBeInTheDocument()
    expect(screen.getByText(/only the access log shortens client addresses/i)).toBeInTheDocument()
    expect(screen.getByText(/shortened client address/i)).toBeInTheDocument()
    expect(screen.getByText(/keeps 14\s+earlier daily copies/i)).toBeInTheDocument()
  })

  it('distinguishes failed-sign-in error logs from the shortened access log', () => {
    render(<PrivacyPage />)

    expect(
      screen.getByText(/full client IP address and the username that was attempted/i),
    ).toBeInTheDocument()
    expect(screen.getByText(/password is left out of that entry/i)).toBeInTheDocument()
    expect(screen.getByText(/successful sign-in is left out of the\s+error log/i)).toBeInTheDocument()
    expect(screen.queryByText(/all logs contain truncated/i)).not.toBeInTheDocument()
  })

  it('states there are no cookies, analytics, or tracking, and no third-party sharing', () => {
    render(<PrivacyPage />)

    expect(
      screen.getByText(/does not use cookies, browser local storage, session storage, analytics/i),
    ).toBeInTheDocument()
    expect(screen.getByText(/not shared with, or transmitted to, any third party/i)).toBeInTheDocument()
    expect(screen.getByText(/internet archive scans of cited source pages/i)).toBeInTheDocument()
  })

  it('shows a contact placeholder for the operator email', () => {
    render(<PrivacyPage />)

    expect(screen.getAllByText('[operator contact email — to be provided]').length).toBeGreaterThan(0)
  })

  it('links back to the site header and footer', () => {
    render(<PrivacyPage />)

    expect(screen.getByRole('link', { name: /generate kundli/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Beta Terms of Use' })).toHaveAttribute('href', '#/terms')
  })
})
