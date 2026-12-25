import type { AmbiguityResolution, NodeType, PlanetId } from './kundli.ts'

export type DashaYearConvention = 'julian_365_25' | 'savana_360'
export type DashaLevel = 'mahadasha' | 'antardasha' | 'pratyantardasha'

export interface PeriodRef {
  mahadasha: number
  antardasha: number
}

export interface VimshottariRequest {
  birth_date: string
  birth_time: string
  latitude: number
  longitude: number
  timezone: string
  ambiguous_time_resolution?: AmbiguityResolution
  settings?: { node_type?: NodeType }
  dasha?: {
    year_convention?: DashaYearConvention
    evaluation_datetime?: string
    include_antardashas?: boolean
    pratyantardasha_for?: PeriodRef[]
  }
}

export interface TraditionalDuration {
  years: number
  months: number
  days: number
}

export interface DashaPeriod {
  level: DashaLevel
  index: number
  path: number[]
  lord: PlanetId
  lord_name: string
  lord_sanskrit: string
  abbreviation: string
  start_utc: string
  end_utc: string
  start_local: string
  end_local: string
  duration_years: number
  duration_days: number
  traditional_duration: TraditionalDuration
  starts_before_birth: boolean
  ends_before_birth: boolean
}

export interface Antardasha extends DashaPeriod {
  pratyantardashas: DashaPeriod[] | null
}

export interface Mahadasha extends DashaPeriod {
  is_birth_mahadasha: boolean
  antardashas: Antardasha[] | null
}

export interface DashaEvaluation {
  datetime_utc: string
  datetime_local: string
  status: 'active' | 'before_birth' | 'after_timeline'
  mahadasha: DashaPeriod | null
  antardasha: DashaPeriod | null
  pratyantardasha: DashaPeriod | null
}

export interface VimshottariResponse {
  system: 'vimshottari'
  birth_details: {
    timezone: string
    utc_datetime: string
    local_datetime: string
    utc_offset: string
  }
  calculation: {
    year_convention: DashaYearConvention
    year_length_days: number
    total_years: number
    sequence: { lord: PlanetId; years: number }[]
    ayanamsa: string
    node_type: NodeType
    time_unit: string
    rounding: string
    intervals: string
    engine_version: string
  }
  moon: {
    longitude: number
    nakshatra: { number: number; name: string; hindi: string }
    pada: number
    nakshatra_lord: PlanetId
    fraction_elapsed: number
    fraction_remaining: number
  }
  balance: {
    lord: PlanetId
    lord_name: string
    years: number
    days: number
    traditional: TraditionalDuration
    elapsed_before_birth_years: number
    end_utc: string
    end_local: string
  }
  evaluation: DashaEvaluation | null
  coverage: { start_utc: string; end_utc: string; years_after_birth: number }
  mahadashas: Mahadasha[]
  disclaimer: string
}
