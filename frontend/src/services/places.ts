import type { PlaceSearchResponse } from '../types/places.ts'
import { apiGet } from './api.ts'

// Mirrors the bounds enforced by `backend/app/services/places_search.py`.
export const MIN_QUERY_LENGTH = 2
export const MAX_QUERY_LENGTH = 100
export const DEFAULT_RESULT_LIMIT = 8

export function searchPlaces(
  query: string,
  limit: number = DEFAULT_RESULT_LIMIT,
  signal?: AbortSignal,
): Promise<PlaceSearchResponse> {
  const params = new URLSearchParams({ q: query, limit: String(limit) })
  return apiGet<PlaceSearchResponse>(`/places/search?${params.toString()}`, { signal })
}
