import type { PlanetPlacement } from '../../types/kundli.ts'

export default function ChartLegend({ planets }: { planets: PlanetPlacement[] }) {
  return (
    <div className="rounded-2xl border border-ivory-200/10 bg-navy-900/40 p-5 text-sm text-ivory-200/80 sm:p-6">
      <h3 className="mb-3 font-display text-lg text-ivory-50">How to read this chart</h3>
      <ul className="grid gap-2 sm:grid-cols-2">
        <li>Each section is a house. The centre-top diamond is house 1 (Lagna); houses run counter-clockwise.</li>
        <li>The small number in the corner of each house is its zodiac sign: 1 = Aries … 12 = Pisces.</li>
        <li>
          <span className="rounded bg-gold-500/15 px-1.5 py-0.5 font-semibold text-gold-300">Asc</span> marks
          the Ascendant, shown with a highlighted house border.
        </li>
        <li>
          A superscript <span className="font-semibold text-ivory-50">R</span> marks an apparently retrograde
          planet. (Rahu and Ketu are always treated as retrograde in this convention.)
        </li>
      </ul>

      <h4 className="mb-2 mt-5 text-xs font-semibold uppercase tracking-wide text-gold-300/80">
        Planet abbreviations
      </h4>
      <dl className="grid grid-cols-3 gap-x-4 gap-y-1.5 sm:grid-cols-5">
        {planets.map((p) => (
          <div key={p.id} className="flex items-baseline gap-1.5">
            <dt className="font-semibold text-gold-300">{p.abbreviation}</dt>
            <dd className="text-ivory-200/80">{p.name}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
