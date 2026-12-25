import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import Footer from './Footer.tsx'

describe('Footer', () => {
  it('links to the Privacy Notice and Terms of Use', () => {
    render(<Footer />)

    expect(screen.getByRole('link', { name: 'Privacy Notice' })).toHaveAttribute('href', '#/privacy')
    expect(screen.getByRole('link', { name: 'Terms of Use' })).toHaveAttribute('href', '#/terms')
  })

  it('keeps the disclaimer and links to the source release', () => {
    render(<Footer />)

    expect(screen.getByText(/not scientifically proven/i)).toBeInTheDocument()
    expect(screen.getByText(/GNU AGPL version 3 only/i)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Source code (AGPL-3.0)' })).toHaveAttribute(
      'href',
      'https://github.com/skillchipacademy/vedic-eng/tree/v0.1.0',
    )
  })
})
