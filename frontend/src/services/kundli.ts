import type { KundliRequest, KundliResponse } from '../types/kundli.ts'
import { apiPost } from './api.ts'

export function generateKundli(request: KundliRequest, signal?: AbortSignal): Promise<KundliResponse> {
  return apiPost<KundliResponse>('/kundli/generate', request, { signal, timeoutMs: 15000 })
}
