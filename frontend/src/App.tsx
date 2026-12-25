import { useEffect } from 'react'

import { useHashRoute } from './hooks/useHashRoute.ts'
import KundliPage from './pages/KundliPage.tsx'
import LandingPage from './pages/LandingPage.tsx'
import PrivacyPage from './pages/PrivacyPage.tsx'
import TermsPage from './pages/TermsPage.tsx'

export default function App() {
  const route = useHashRoute()

  useEffect(() => {
    const anchor = window.location.hash.slice(1)
    if (route === 'home' && anchor && !anchor.startsWith('/')) {
      document.getElementById(anchor)?.scrollIntoView()
    } else {
      window.scrollTo?.(0, 0)
    }
  }, [route])

  if (route === 'kundli') return <KundliPage />
  if (route === 'privacy') return <PrivacyPage />
  if (route === 'terms') return <TermsPage />
  return <LandingPage />
}
