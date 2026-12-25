import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import Footer from './Footer.tsx'

describe('Footer', () => {
  it('links to the Privacy Notice and Beta Terms of Use', () => {
    render(<Footer />)

    expect(screen.getByRole('link', { name: 'Privacy Notice' })).toHaveAttribute('href', '#/privacy')
    expect(screen.getByRole('link', { name: 'Beta Terms of Use' })).toHaveAttribute('href', '#/terms')
  })

  it('keeps the existing disclaimer and copyright line', () => {
    render(<Footer />)

    expect(screen.getByText(/not scientifically proven/i)).toBeInTheDocument()
    expect(screen.getByText(/all rights reserved/i)).toBeInTheDocument()
  })
})
