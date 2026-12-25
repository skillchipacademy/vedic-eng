import { useCallback, useEffect, useRef, useState } from 'react'

import { ApiError, fetchHealth } from '../services/api.ts'
import type { HealthResponse } from '../types/api.ts'

export type BackendHealthState =
  | { status: 'checking' }
  | { status: 'online'; data: HealthResponse }
  | { status: 'offline'; message: string }

export function useBackendHealth() {
  const [state, setState] = useState<BackendHealthState>({ status: 'checking' })
  const controllerRef = useRef<AbortController | null>(null)

  const check = useCallback(async () => {
    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller
    setState({ status: 'checking' })

    try {
      const data = await fetchHealth(controller.signal)
      if (!controller.signal.aborted) setState({ status: 'online', data })
    } catch (err) {
      if (controller.signal.aborted) return
      const message = err instanceof ApiError ? err.message : 'Unexpected error.'
      setState({ status: 'offline', message })
    }
  }, [])

  useEffect(() => {
    void check()
    return () => controllerRef.current?.abort()
  }, [check])

  return { state, recheck: check }
}
