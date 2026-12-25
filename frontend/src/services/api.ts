import { appConfig } from '../config.ts'
import type { ApiErrorBody, ApiErrorDetail, HealthResponse } from '../types/api.ts'

const DEFAULT_TIMEOUT_MS = 8000

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: ApiErrorDetail[]

  constructor(message: string, status: number, code: string, details: ApiErrorDetail[] = []) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  if (typeof value !== 'object' || value === null || !('error' in value)) return false
  const error = (value as { error: unknown }).error
  return typeof error === 'object' && error !== null && 'code' in error && 'message' in error
}

interface RequestOptions {
  signal?: AbortSignal
  timeoutMs?: number
}

async function apiRequest<T>(
  method: 'GET' | 'POST',
  path: string,
  body: unknown,
  { signal, timeoutMs = DEFAULT_TIMEOUT_MS }: RequestOptions,
): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  const onExternalAbort = () => controller.abort()
  signal?.addEventListener('abort', onExternalAbort)

  try {
    let response: Response
    try {
      response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
        method,
        headers: {
          Accept: 'application/json',
          ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
        },
        body: body === undefined ? undefined : JSON.stringify(body),
        credentials: 'same-origin',
        signal: controller.signal,
      })
    } catch {
      if (controller.signal.aborted && !signal?.aborted) {
        throw new ApiError('The server took too long to respond.', 0, 'timeout')
      }
      throw new ApiError('Unable to reach the server.', 0, 'network_error')
    }

    const payload: unknown = await response.json().catch(() => null)

    if (!response.ok) {
      if (isApiErrorBody(payload)) {
        const { message, code, details } = payload.error
        throw new ApiError(message, response.status, code, details ?? [])
      }
      throw new ApiError(`Request failed with status ${response.status}.`, response.status, 'http_error')
    }

    if (payload === null) {
      throw new ApiError('The server returned an invalid response.', response.status, 'invalid_response')
    }

    return payload as T
  } finally {
    clearTimeout(timer)
    signal?.removeEventListener('abort', onExternalAbort)
  }
}

export function apiGet<T>(path: string, options: RequestOptions = {}): Promise<T> {
  return apiRequest<T>('GET', path, undefined, options)
}

export function apiPost<T>(path: string, body: unknown, options: RequestOptions = {}): Promise<T> {
  return apiRequest<T>('POST', path, body, options)
}

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const body = await apiGet<HealthResponse>('/health', { signal })
  if (body.status !== 'ok') {
    throw new ApiError('Backend reported an unhealthy status.', 200, 'unhealthy')
  }
  return body
}
