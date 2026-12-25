import type { ReactNode } from 'react'

import Footer from './Footer.tsx'
import Header from './Header.tsx'

interface LegalPageProps {
  title: string
  intro?: ReactNode
  children: ReactNode
}

/** Shared layout for the Privacy Notice and Beta Terms pages: same header,
 * footer and readable single-column measure as the rest of the site, sized
 * for both mobile and desktop. */
export default function LegalPage({ title, intro, children }: LegalPageProps) {
  return (
    <div className="min-h-screen">
      <Header />
      <main className="mx-auto max-w-3xl px-5 py-12 sm:px-8 sm:py-16">
        <h1 className="font-display text-4xl font-semibold text-ivory-50 sm:text-5xl">{title}</h1>
        {intro && <div className="mt-4 text-sm leading-relaxed text-ivory-200/70">{intro}</div>}
        <div className="prose-legal mt-10 space-y-10">{children}</div>
      </main>
      <Footer />
    </div>
  )
}
