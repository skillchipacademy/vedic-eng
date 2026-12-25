import type { VimshottariRequest, VimshottariResponse } from '../types/dasha.ts'
import type { KundliRequest } from '../types/kundli.ts'
import { apiPost } from './api.ts'

export function fetchVimshottari(request: VimshottariRequest, signal?: AbortSignal): Promise<VimshottariResponse> {
  return apiPost<VimshottariResponse>('/dasha/vimshottari', request, { signal, timeoutMs: 15000 })
}

/** Birth fields needed for the Dasha calculation; name and place are deliberately not sent. */
export function birthFieldsFrom(request: KundliRequest): Omit<VimshottariRequest, 'dasha'> {
  return {
    birth_date: request.birth_date,
    birth_time: request.birth_time,
    latitude: request.latitude,
    longitude: request.longitude,
    timezone: request.timezone,
    ...(request.ambiguous_time_resolution ? { ambiguous_time_resolution: request.ambiguous_time_resolution } : {}),
    ...(request.settings ? { settings: request.settings } : {}),
  }
}
