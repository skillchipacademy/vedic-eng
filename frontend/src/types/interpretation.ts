import type { PlanetId } from './kundli.ts'

export type InterpretationSectionId = 'lagna' | 'houses' | 'moon_sign' | 'nakshatra'

export type VerificationStatus = 'unverified' | 'in_review' | 'verified' | 'disputed' | 'rejected'

/** Minimal placement the interpretation endpoint needs for one graha; copied from an
 *  existing Kundli response, never recalculated (see `services/interpretation.ts`). */
export interface GrahaPlacement {
  id: PlanetId
  sign: number
  house: number
}

/** Chart facts accepted by `POST /interpretation/kundli`. No birth date, time or location. */
export interface ChartFacts {
  lagna_sign: number
  moon_sign: number
  birth_nakshatra: number
  planets: GrahaPlacement[]
}

export interface InterpretationSource {
  citation: string
  locator: string | null
  chapter: string | null
  stanza: string | null
  page: string | null
  scan_url: string | null
  passage_type: string | null
  relation: string
  verification_status: VerificationStatus
  note: string | null
}

export interface InterpretationItem {
  rule_id: string
  rule_version: number
  status: VerificationStatus
  fact: { kind: 'calculated'; text: string }
  interpretation: { kind: 'traditional_jyotish'; title: string; text: string; themes: string[] }
  caveats: string[]
  sources: InterpretationSource[]
}

export interface InterpretationSectionResult {
  id: InterpretationSectionId
  title: string
  items: InterpretationItem[]
}

export interface InterpretationResponse {
  engine_version: string
  ruleset_version: string
  notice: string
  sections: InterpretationSectionResult[]
  omitted: { unverified_rules: number }
  disclaimer: string
}
