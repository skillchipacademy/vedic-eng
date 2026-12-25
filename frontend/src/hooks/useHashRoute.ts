import { useEffect, useState } from 'react'

export type Route = 'home' | 'kundli' | 'privacy' | 'terms'

// Routes use "#/path"; any other hash (e.g. "#features") is an in-page anchor on home.
export function routeFromHash(hash: string): Route {
  if (hash.startsWith('#/kundli')) return 'kundli'
  if (hash.startsWith('#/privacy')) return 'privacy'
  if (hash.startsWith('#/terms')) return 'terms'
  return 'home'
}

export function useHashRoute(): Route {
  const [route, setRoute] = useState<Route>(() => routeFromHash(window.location.hash))

  useEffect(() => {
    const onChange = () => setRoute(routeFromHash(window.location.hash))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return route
}
