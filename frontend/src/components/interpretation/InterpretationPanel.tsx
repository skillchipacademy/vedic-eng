import { useEffect, useId, useMemo, useState } from 'react'

import { ApiError } from '../../services/api.ts'
import { fetchInterpretation } from '../../services/interpretation.ts'
import type { ChartFacts, InterpretationResponse, InterpretationSectionId } from '../../types/interpretation.ts'
import InterpretationCard from './InterpretationCard.tsx'

interface InterpretationPanelProps {
  chart: ChartFacts
}

const SECTIONS: { id: InterpretationSectionId; label: string }[] = [
  { id: 'lagna', label: 'Lagna' },
  { id: 'houses', label: 'Houses' },
  { id: 'moon_sign', label: 'Moon sign' },
  { id: 'nakshatra', label: 'Nakshatra' },
]

export const BETA_PREVIEW_NOTICE =
  'Beta preview — These traditional interpretations have not yet been independently verified.'

function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : 'The interpretation could not be loaded.'
}

export default function InterpretationPanel({ chart }: InterpretationPanelProps) {
  const uid = useId()
  const [data, setData] = useState<InterpretationResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [activeSection, setActiveSection] = useState<InterpretationSectionId>('lagna')

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError(null)
    fetchInterpretation(
      chart,
      SECTIONS.map((section) => section.id),
      controller.signal,
    )
      .then((result) => {
        if (controller.signal.aborted) return
        setData(result)
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        setData(null)
        setError(errorMessage(err))
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [chart])

  const sectionsById = useMemo(() => {
    const map = new Map<InterpretationSectionId, InterpretationResponse['sections'][number]>()
    data?.sections.forEach((section) => map.set(section.id, section))
    return map
  }, [data])

  const current = sectionsById.get(activeSection) ?? null
  const totalItems = data ? data.sections.reduce((count, section) => count + section.items.length, 0) : 0
  const hasPreliminary =
    data?.sections.some((section) => section.items.some((item) => item.status !== 'verified')) ?? false

  return (
    <section aria-labelledby={`${uid}-heading`} className="space-y-6">
      <header>
        <h3 id={`${uid}-heading`} className="font-display text-2xl text-ivory-50">
          Traditional interpretation
        </h3>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ivory-200/75">
          {data?.notice ??
            "Traditional Jyotish readings for this chart, drawn from classical sources and kept separate from the calculated chart facts above."}
        </p>
      </header>

      {!loading && !error && hasPreliminary && (
        <p
          role="note"
          className="rounded-xl border border-gold-400/50 bg-gold-500/10 px-4 py-3 text-sm font-medium leading-relaxed text-gold-200"
        >
          {BETA_PREVIEW_NOTICE}
        </p>
      )}

      <div role="tablist" aria-label="Interpretation categories" className="flex flex-wrap gap-2">
        {SECTIONS.map(({ id, label }) => {
          const count = sectionsById.get(id)?.items.length
          return (
            <button
              key={id}
              type="button"
              role="tab"
              id={`${uid}-tab-${id}`}
              aria-selected={activeSection === id}
              aria-controls={`${uid}-panel-${id}`}
              onClick={() => setActiveSection(id)}
              className={`rounded-full border px-3.5 py-1.5 text-sm font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/40 ${
                activeSection === id
                  ? 'border-gold-400 bg-gold-500/15 text-gold-200'
                  : 'border-ivory-200/15 text-ivory-200/70 hover:border-gold-500/30 hover:text-ivory-100'
              }`}
            >
              {label}
              {count !== undefined && <span className="ml-1.5 text-xs text-ivory-200/50">({count})</span>}
            </button>
          )
        })}
      </div>

      {loading && (
        <p role="status" className="text-sm text-ivory-200/70">
          Loading traditional interpretations…
        </p>
      )}

      {error && (
        <p role="alert" className="rounded-xl bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </p>
      )}

      {!loading && !error && data && (
        <div
          id={`${uid}-panel-${activeSection}`}
          role="tabpanel"
          aria-labelledby={`${uid}-tab-${activeSection}`}
          className="space-y-4"
        >
          {totalItems === 0 ? (
            <p className="rounded-xl border border-ivory-200/10 bg-navy-900/40 p-4 text-sm text-ivory-200/70">
              No interpretations are available for this chart yet. Every classical-source reading is still
              awaiting independent human verification before it can be published here.
            </p>
          ) : current && current.items.length > 0 ? (
            <div className={current.id === 'houses' ? 'grid gap-4 sm:grid-cols-2' : 'space-y-4'}>
              {current.items.map((item) => (
                <InterpretationCard key={item.rule_id} item={item} />
              ))}
            </div>
          ) : (
            <p className="rounded-xl border border-ivory-200/10 bg-navy-900/40 p-4 text-sm text-ivory-200/70">
              This category has no interpretation available right now. It may still be awaiting independent
              source verification.
            </p>
          )}

          {data.omitted.unverified_rules > 0 && (
            <p className="text-xs text-ivory-200/55">
              {data.omitted.unverified_rules} interpretation{data.omitted.unverified_rules === 1 ? '' : 's'} omitted,
              pending independent source verification.
            </p>
          )}

          <p className="rounded-xl border border-gold-500/20 bg-navy-900/50 p-4 text-sm leading-relaxed text-ivory-200/80">
            {data.disclaimer}
          </p>
        </div>
      )}
    </section>
  )
}
