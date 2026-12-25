import { useMemo, useRef, useState } from 'react'

import VimshottariDasha from '../components/dasha/VimshottariDasha.tsx'
import Footer from '../components/Footer.tsx'
import Header from '../components/Header.tsx'
import InterpretationPanel from '../components/interpretation/InterpretationPanel.tsx'
import BirthDetailsForm, {
  type AmbiguityPrompt,
  type BirthFormValues,
  type FieldErrors,
} from '../components/kundli/BirthDetailsForm.tsx'
import ChartLegend from '../components/kundli/ChartLegend.tsx'
import KundliSummary from '../components/kundli/KundliSummary.tsx'
import NorthIndianChart from '../components/kundli/NorthIndianChart.tsx'
import PlanetTable from '../components/kundli/PlanetTable.tsx'
import { ApiError } from '../services/api.ts'
import { chartFactsFrom } from '../services/interpretation.ts'
import { generateKundli } from '../services/kundli.ts'
import type { KundliRequest, KundliResponse } from '../types/kundli.ts'

const FORM_FIELDS = new Set<keyof BirthFormValues>([
  'name',
  'birth_date',
  'birth_time',
  'latitude',
  'longitude',
  'timezone',
])

export default function KundliPage() {
  const [kundli, setKundli] = useState<KundliResponse | null>(null)
  const [chartRequest, setChartRequest] = useState<KundliRequest | null>(null)
  const [chartCount, setChartCount] = useState(0)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [ambiguity, setAmbiguity] = useState<AmbiguityPrompt | null>(null)
  const resultsRef = useRef<HTMLElement>(null)

  // Built entirely from the already-calculated Kundli response; nothing is recalculated
  // and no birth date, time or location is sent to the interpretation endpoint.
  const interpretationChart = useMemo(() => (kundli ? chartFactsFrom(kundli) : null), [kundli])

  // A later edit no longer matches the chart on screen. Dasha evaluation date
  // and year convention recalculate periods for this same chart, so they do
  // not come through here.
  function clearResults() {
    setKundli(null)
    setChartRequest(null)
    setError(null)
    setFieldErrors({})
    setAmbiguity(null)
  }

  async function handleSubmit(request: KundliRequest) {
    setSubmitting(true)
    setError(null)
    setFieldErrors({})
    setAmbiguity(null)
    try {
      const result = await generateKundli(request)
      setKundli(result)
      setChartRequest(request)
      setChartCount((n) => n + 1)
      requestAnimationFrame(() => resultsRef.current?.scrollIntoView?.({ behavior: 'smooth' }))
    } catch (err) {
      setKundli(null)
      setChartRequest(null)
      if (!(err instanceof ApiError)) {
        setError('Something went wrong. Please try again.')
      } else if (err.code === 'ambiguous_local_time') {
        setAmbiguity({ message: err.message, options: err.details.filter((d) => d.option) })
      } else {
        const mapped: FieldErrors = {}
        for (const detail of err.details) {
          const field = detail.field?.split('.')[0] as keyof BirthFormValues | undefined
          if (field && FORM_FIELDS.has(field)) mapped[field] = detail.message
        }
        setFieldErrors(mapped)
        setError(Object.keys(mapped).length ? 'Please correct the highlighted fields.' : err.message)
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen">
      <div className="celestial-bg">
        <Header />
        <section className="mx-auto max-w-4xl px-5 pb-12 pt-6 sm:px-8">
          <h1 className="font-display text-4xl font-semibold text-ivory-50 sm:text-5xl">Generate your Kundli</h1>
          <p className="mt-3 max-w-2xl text-ivory-200/80">
            Enter birth details to calculate a sidereal (Lahiri) birth chart. Birth details are used only to
            calculate this chart and are not stored.
          </p>
          <div className="mt-8 rounded-2xl border border-gold-500/20 bg-navy-900/70 p-5 shadow-xl shadow-black/30 sm:p-8">
            <BirthDetailsForm
              onSubmit={handleSubmit}
              submitting={submitting}
              serverFieldErrors={fieldErrors}
              ambiguity={ambiguity}
              onInputChange={clearResults}
            />
            {error && (
              <p role="alert" className="mt-4 rounded-xl bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
                {error}
              </p>
            )}
          </div>
        </section>
      </div>

      {kundli && (
        <main ref={resultsRef} className="mx-auto max-w-6xl space-y-10 px-5 py-12 sm:px-8" aria-live="polite">
          <header>
            <h2 className="font-display text-3xl font-semibold text-ivory-50">
              Kundli for {kundli.birth_details.name}
            </h2>
            {kundli.birth_details.place_name && (
              <p className="text-ivory-200/70">{kundli.birth_details.place_name}</p>
            )}
          </header>

          <KundliSummary kundli={kundli} />

          <section>
            <h3 className="mb-4 text-center font-display text-2xl text-ivory-50 sm:text-left">
              Rashi chart (North Indian)
            </h3>
            <div className="mx-auto max-w-xl rounded-2xl border border-gold-500/25 bg-navy-900/70 p-5 shadow-lg shadow-black/20 sm:p-6 lg:max-w-2xl">
              <NorthIndianChart houses={kundli.houses} planets={kundli.planets} />
            </div>
            <div className="mx-auto mt-6 max-w-3xl">
              <ChartLegend planets={kundli.planets} />
            </div>
          </section>

          <section>
            <h3 className="mb-3 font-display text-2xl text-ivory-50">Planetary positions (sidereal)</h3>
            <PlanetTable lagna={kundli.lagna} planets={kundli.planets} />
          </section>

          {chartRequest && <VimshottariDasha key={`dasha-${chartCount}`} request={chartRequest} />}

          {interpretationChart && (
            <InterpretationPanel key={`interpretation-${chartCount}`} chart={interpretationChart} />
          )}

          <p className="rounded-xl border border-gold-500/20 bg-navy-900/50 p-4 text-sm leading-relaxed text-ivory-200/80">
            {kundli.disclaimer}
          </p>
        </main>
      )}

      <Footer />
    </div>
  )
}
