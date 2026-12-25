import { describe, expect, it } from 'vitest'

import { routeFromHash } from './useHashRoute.ts'

describe('routeFromHash', () => {
  it.each([
    ['', 'home'],
    ['#/', 'home'],
    ['#features', 'home'],
    ['#/kundli', 'kundli'],
    ['#/privacy', 'privacy'],
    ['#/terms', 'terms'],
    ['#/terms/', 'terms'],
    ['#/unknown', 'home'],
  ])('%s -> %s', (hash, route) => {
    expect(routeFromHash(hash)).toBe(route)
  })
})
