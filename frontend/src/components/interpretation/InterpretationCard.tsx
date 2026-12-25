import type { InterpretationItem, VerificationStatus } from '../../types/interpretation.ts'

const STATUS_LABEL: Record<VerificationStatus, string> = {
  unverified: 'Unverified',
  in_review: 'In review',
  verified: 'Verified',
  disputed: 'Disputed',
  rejected: 'Rejected',
}

const STATUS_STYLE: Record<VerificationStatus, string> = {
  unverified: 'bg-gold-500/10 text-gold-300',
  in_review: 'bg-sky-400/15 text-sky-200',
  verified: 'bg-emerald-400/15 text-emerald-300',
  disputed: 'bg-rose-500/15 text-rose-200',
  rejected: 'bg-rose-500/20 text-rose-200',
}

/**
 * Headings drop editorial notes about how a name was printed in a source edition.
 * The stored rule title, body, citations and metadata are left unchanged.
 */
export function interpretationHeading(title: string): string {
  return title.replace(/\s*\(printed '[^']*' in \d{4}\)/g, '').trim()
}

function StatusBadge({ status }: { status: VerificationStatus }) {
  return (
    <span className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${STATUS_STYLE[status]}`}>
      {STATUS_LABEL[status]}
    </span>
  )
}

function locatorText(source: InterpretationItem['sources'][number]): string | null {
  if (source.locator) return source.locator
  const parts = [
    source.chapter && `Ch. ${source.chapter}`,
    source.stanza && `st. ${source.stanza}`,
    source.page && `p. ${source.page}`,
  ].filter(Boolean)
  return parts.length ? parts.join(', ') : null
}

export default function InterpretationCard({ item }: { item: InterpretationItem }) {
  const verified = item.status === 'verified'
  return (
    <article className="rounded-2xl border border-ivory-200/15 bg-navy-900/60 p-5">
      <div className="flex items-start justify-between gap-3">
        <h4 className="font-display text-lg font-semibold text-ivory-50">
          {interpretationHeading(item.interpretation.title)}
        </h4>
        <StatusBadge status={item.status} />
      </div>

      <div className="mt-3">
        <p className="text-xs font-medium uppercase tracking-wide text-gold-300/70">Calculated fact</p>
        <p className="mt-1 text-sm text-ivory-200/90">{item.fact.text}</p>
      </div>

      <div className="mt-3">
        <p className="text-xs font-medium uppercase tracking-wide text-gold-300/70">
          Traditional interpretation{!verified && ' (not independently verified)'}
        </p>
        <p className="mt-1 text-sm leading-relaxed text-ivory-200/85">{item.interpretation.text}</p>
      </div>

      {item.interpretation.themes.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-1.5">
          {item.interpretation.themes.map((theme) => (
            <li key={theme} className="rounded-full bg-navy-800/80 px-2.5 py-0.5 text-xs text-ivory-200/70">
              {theme}
            </li>
          ))}
        </ul>
      )}

      {item.caveats.length > 0 && (
        <details className="group mt-3 text-sm">
          <summary className="cursor-pointer list-none font-medium text-ivory-100 marker:content-none">
            <span className="inline-flex items-center gap-2">
              Caveats
              <span className="text-ivory-200/40 transition group-open:rotate-180">⌄</span>
            </span>
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-relaxed text-ivory-200/70">
            {item.caveats.map((caveat) => (
              <li key={caveat}>{caveat}</li>
            ))}
          </ul>
        </details>
      )}

      {item.sources.length > 0 && (
        <details className="group mt-3 text-sm">
          <summary className="cursor-pointer list-none font-medium text-ivory-100 marker:content-none">
            <span className="inline-flex items-center gap-2">
              Source references ({item.sources.length})
              <span className="text-ivory-200/40 transition group-open:rotate-180">⌄</span>
            </span>
          </summary>
          <ul className="mt-2 space-y-2">
            {item.sources.map((source, index) => (
              <li
                key={`${source.citation}-${index}`}
                className="rounded-xl border border-ivory-200/10 bg-navy-950/40 p-3 text-xs leading-relaxed text-ivory-200/75"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium text-ivory-100">{source.citation}</span>
                  <StatusBadge status={source.verification_status} />
                </div>
                {locatorText(source) && <p className="mt-1">{locatorText(source)}</p>}
                {source.scan_url && (
                  <a
                    href={source.scan_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-1 inline-flex min-h-8 items-center text-gold-300 underline-offset-2 hover:underline"
                  >
                    View source scan
                  </a>
                )}
                {source.note && <p className="mt-1 text-ivory-200/60">{source.note}</p>}
              </li>
            ))}
          </ul>
        </details>
      )}
    </article>
  )
}
