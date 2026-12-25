import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import TermsPage from './TermsPage.tsx'

describe('TermsPage', () => {
  it('explains public access and provides a working email link', () => {
    render(<TermsPage />)

    expect(screen.getByRole('heading', { level: 1, name: 'Terms of Use' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'anandh.zephyr@gmail.com' })).toHaveAttribute(
      'href',
      'mailto:anandh.zephyr@gmail.com',
    )
    expect(screen.queryByText(/beta|invited/i)).not.toBeInTheDocument()
    expect(screen.getByText(/free to use without an account/i)).toBeInTheDocument()
    expect(screen.getByText(/Unverified interpretations are disabled/i)).toBeInTheDocument()
    expect(screen.getByText(/software license rights/i)).toBeInTheDocument()
  })

  it('clarifies the content is not professional medical, legal or financial advice', () => {
    render(<TermsPage />)

    expect(
      screen.getByText(
        /nothing on this site is, or should\s+be treated as, medical, legal, financial/i,
      ),
    ).toBeInTheDocument()
    expect(screen.getByText(/do not make a medical, legal, financial/i)).toBeInTheDocument()
  })

  it('does not promise guaranteed accuracy or outcomes', () => {
    render(<TermsPage />)

    expect(screen.queryByText(/guaranteed accurate/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/100% accurate/i)).not.toBeInTheDocument()
    expect(screen.getByText(/make no guarantee about the accuracy/i)).toBeInTheDocument()
  })

  it('links back to the Privacy Notice', () => {
    render(<TermsPage />)

    const links = screen.getAllByRole('link', { name: 'Privacy Notice' })
    for (const link of links) expect(link).toHaveAttribute('href', '#/privacy')
  })
})
