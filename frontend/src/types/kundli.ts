export type NodeType = 'mean' | 'true'
export type AmbiguityResolution = 'earlier' | 'later'

export interface KundliRequest {
  name: string
  birth_date: string
  birth_time: string
  latitude: number
  longitude: number
  timezone: string
  place_name?: string
  ambiguous_time_resolution?: AmbiguityResolution
  settings?: { node_type?: NodeType }
}

export interface ZodiacSign {
  number: number
  name: string
  sanskrit: string
  hindi: string
}

export interface NakshatraPlacement {
  number: number
  name: string
  hindi: string
  lord: string
  pada: number
  degrees_into: number
  fraction_elapsed: number
}

export interface Point {
  longitude: number
  longitude_dms: string
  sign: ZodiacSign
  degree_in_sign: number
  degree_in_sign_dms: string
  nakshatra: NakshatraPlacement
}

export type PlanetId = 'sun' | 'moon' | 'mars' | 'mercury' | 'jupiter' | 'venus' | 'saturn' | 'rahu' | 'ketu'

export interface PlanetPlacement extends Point {
  id: PlanetId
  name: string
  sanskrit: string
  hindi: string
  abbreviation: string
  latitude: number
  speed: number
  is_retrograde: boolean | null
  house: number
}

export interface HousePlacement {
  number: number
  sign: ZodiacSign
  planets: PlanetId[]
}

export interface KundliResponse {
  birth_details: {
    name: string
    place_name: string | null
    birth_date: string
    birth_time: string
    latitude: number
    longitude: number
    timezone: string
    local_datetime: string
    utc_offset: string
    timezone_abbreviation: string | null
    is_dst: boolean | null
    was_ambiguous: boolean
  }
  utc_datetime: string
  julian_day_ut: number
  calculation: {
    zodiac: string
    ayanamsa: string
    ayanamsa_value: number
    ayanamsa_dms: string
    node_type: NodeType
    house_system: string
    positions: string
    ephemeris: string
    library: string
    engine_version: string
  }
  lagna: Point
  moon_sign: ZodiacSign
  birth_nakshatra: NakshatraPlacement
  planets: PlanetPlacement[]
  houses: HousePlacement[]
  disclaimer: string
}
