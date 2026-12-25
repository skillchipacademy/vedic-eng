import type { KundliResponse } from '../types/kundli.ts'
import type { ChartFacts, InterpretationResponse, InterpretationSectionId } from '../types/interpretation.ts'
import { apiPost } from './api.ts'

const ALL_SECTIONS: InterpretationSectionId[] = ['lagna', 'houses', 'moon_sign', 'nakshatra']

/**
 * Chart facts for `/interpretation/kundli`, built entirely from an existing
 * `/kundli/generate` response. Nothing is recalculated and no birth date,
 * time or location is included (the interpretation endpoint does not
 * accept them).
 */
export function chartFactsFrom(kundli: KundliResponse): ChartFacts {
  return {
    lagna_sign: kundli.lagna.sign.number,
    moon_sign: kundli.moon_sign.number,
    birth_nakshatra: kundli.birth_nakshatra.number,
    planets: kundli.planets.map((planet) => ({
      id: planet.id,
      sign: planet.sign.number,
      house: planet.house,
    })),
  }
}

export function fetchInterpretation(
  chart: ChartFacts,
  sections: InterpretationSectionId[] = ALL_SECTIONS,
  signal?: AbortSignal,
): Promise<InterpretationResponse> {
  return apiPost<InterpretationResponse>('/interpretation/kundli', { chart, sections }, { signal, timeoutMs: 15000 })
}
