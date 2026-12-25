import type { KundliResponse } from '../../types/kundli.ts'

interface SummaryCardProps {
  title: string
  value: string
  subvalue?: string
  detail: string
  primary?: boolean
}

function SummaryCard({ title, value, subvalue, detail, primary = false }: SummaryCardProps) {
  return (
    <div
      className={
        primary
          ? 'rounded-2xl border-2 border-gold-400 bg-gradient-to-br from-gold-500/15 to-navy-900/70 p-6 shadow-lg shadow-gold-500/10'
          : 'rounded-2xl border border-ivory-200/15 bg-navy-900/60 p-5'
      }
    >
      <p
        className={
          primary
            ? 'text-xs font-semibold uppercase tracking-wider text-gold-300'
            : 'text-xs font-medium uppercase tracking-wide text-gold-300/70'
        }
      >
        {title}
      </p>
      <p
        className={
          primary
            ? 'mt-1.5 font-display text-3xl font-bold text-ivory-50 sm:text-4xl'
            : 'mt-1.5 font-display text-2xl font-semibold text-ivory-50'
        }
      >
        {value}
      </p>
      {subvalue && <p className="mt-0.5 text-sm text-ivory-200/60">{subvalue}</p>}
      <p className="mt-2 text-sm text-ivory-200/70">{detail}</p>
    </div>
  )
}

export default function KundliSummary({ kundli }: { kundli: KundliResponse }) {
  const { lagna, moon_sign: moon, birth_nakshatra: nak, calculation: calc, birth_details: birth } = kundli

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-3">
        <SummaryCard
          primary
          title="Lagna (Ascendant)"
          value={lagna.sign.name}
          subvalue={lagna.sign.sanskrit}
          detail={`${lagna.degree_in_sign_dms} into ${lagna.sign.name}`}
        />
        <SummaryCard
          title="Moon sign (Rashi)"
          value={moon.name}
          subvalue={`${moon.sanskrit} · ${moon.hindi}`}
          detail="The sign occupied by the Moon at birth"
        />
        <SummaryCard
          title="Birth Nakshatra"
          value={nak.name}
          subvalue={`${nak.hindi} · Pada ${nak.pada}`}
          detail={`Ruling planet (lord): ${nak.lord}`}
        />
      </div>

      <details className="group rounded-2xl border border-ivory-200/10 bg-navy-900/40 p-5 text-sm open:pb-5">
        <summary className="cursor-pointer list-none font-medium text-ivory-100 marker:content-none">
          <span className="inline-flex items-center gap-2">
            Calculation details
            <span className="text-ivory-200/40 transition group-open:rotate-180">⌄</span>
          </span>
        </summary>
        <dl className="mt-4 grid gap-x-6 gap-y-3 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <dt className="text-ivory-200/50">Local birth time</dt>
            <dd className="text-ivory-50">
              {birth.birth_date} {birth.birth_time} ({birth.timezone}, UTC{birth.utc_offset})
            </dd>
          </div>
          <div>
            <dt className="text-ivory-200/50">Universal Time (UTC)</dt>
            <dd className="text-ivory-50">{kundli.utc_datetime.replace('T', ' ').replace('Z', ' UTC')}</dd>
          </div>
          <div>
            <dt className="text-ivory-200/50">Coordinates</dt>
            <dd className="text-ivory-50">
              {birth.latitude.toFixed(4)}°, {birth.longitude.toFixed(4)}°
            </dd>
          </div>
          <div>
            <dt className="text-ivory-200/50">Ayanamsa</dt>
            <dd className="capitalize text-ivory-50">
              {calc.ayanamsa} · {calc.ayanamsa_dms}
            </dd>
          </div>
          <div>
            <dt className="text-ivory-200/50">Houses · Nodes</dt>
            <dd className="text-ivory-50">Whole sign · {calc.node_type === 'mean' ? 'Mean' : 'True'} node</dd>
          </div>
          <div>
            <dt className="text-ivory-200/50">Ephemeris</dt>
            <dd className="text-ivory-50">
              {calc.library} ({calc.ephemeris})
            </dd>
          </div>
        </dl>
      </details>
    </div>
  )
}
