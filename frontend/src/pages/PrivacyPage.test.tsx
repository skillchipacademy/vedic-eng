import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import PrivacyPage from './PrivacyPage.tsx'

describe('PrivacyPage', () => {
  it('explains public access and provides a working email link', () => {
    render(<PrivacyPage />)

    expect(screen.getByRole('heading', { level: 1, name: 'Privacy Notice' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'anandh.zephyr@gmail.com' })).toHaveAttribute(
      'href',
      'mailto:anandh.zephyr@gmail.com',
    )
    expect(screen.queryByText(/beta|invited/i)).not.toBeInTheDocument()
    expect(screen.getByText(/shortened client address/i)).toBeInTheDocument()
    expect(screen.getByText(/full IP address/i)).toBeInTheDocument()
    expect(screen.getByText(/14 rotated copies/i)).toBeInTheDocument()
    expect(screen.getByText(/excludes query strings/i)).toBeInTheDocument()
    expect(screen.getByText(/local, offline copy/i)).toBeInTheDocument()
    expect(screen.getByText(/does not use cookies/i)).toBeInTheDocument()
    expect(screen.getByText(/do not save birth details/i)).toBeInTheDocument()
  })

  it('links back to the site header and footer', () => {
    render(<PrivacyPage />)

    expect(screen.getByRole('link', { name: /generate kundli/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Terms of Use' })).toHaveAttribute('href', '#/terms')
  })
})
