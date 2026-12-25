import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import TermsPage from './TermsPage.tsx'

describe('TermsPage', () => {
  it('renders the heading and states the service is experimental and may change', () => {
    render(<TermsPage />)

    expect(screen.getByRole('heading', { level: 1, name: 'Beta Terms of Use' })).toBeInTheDocument()
    expect(screen.getByText(/experimental, pre-release service/i)).toBeInTheDocument()
    expect(screen.getByText(/at any time, including without advance notice/i)).toBeInTheDocument()
    expect(screen.getByText(/no guarantee of uptime/i)).toBeInTheDocument()
  })

  it('states interpretations are preliminary and may contain errors, without overclaiming verified content', () => {
    render(<TermsPage />)

    expect(screen.getByText(/preliminary and may contain errors/i)).toBeInTheDocument()
    expect(screen.getByText(/have not yet been independently checked/i)).toBeInTheDocument()
    expect(screen.getByText(/disputed or rejected interpretations are never shown/i)).toBeInTheDocument()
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

  it('shows a contact placeholder for the operator email', () => {
    render(<TermsPage />)

    expect(screen.getAllByText('[operator contact email — to be provided]').length).toBeGreaterThan(0)
  })

  it('links back to the Privacy Notice', () => {
    render(<TermsPage />)

    expect(screen.getByRole('link', { name: 'Privacy Notice' })).toHaveAttribute('href', '#/privacy')
  })
})
