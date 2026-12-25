/** Matches `backend/app/services/places_search.py::PlaceMatch.to_dict()`. */

export type PlaceMatchKind = 'primary' | 'ascii' | 'alternate'
export type PlaceMatchType = 'exact' | 'prefix'

export interface PlaceMatch {
  geoname_id: number
  name: string
  /** The name that actually matched the query; may differ from `name` for an alternate/historical name. */
  matched_name: string
  matched_kind: PlaceMatchKind
  match: PlaceMatchType
  country_code: string
  country_name: string
  admin1_code: string
  admin1_name: string
  latitude: number
  longitude: number
  timezone: string
  population: number
}

export interface PlaceSearchAttribution {
  name: string
  license: string
  license_url: string
}

/** Response body of `GET /api/v1/places/search`. */
export interface PlaceSearchResponse {
  query: string
  limit: number
  results: PlaceMatch[]
  attribution: PlaceSearchAttribution
}
