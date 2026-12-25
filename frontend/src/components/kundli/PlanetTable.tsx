import type { Point, PlanetPlacement } from '../../types/kundli.ts'

function retrogradeLabel(value: boolean | null): string {
  if (value === null) return '—'
  return value ? 'Yes' : 'No'
}

interface PlanetTableProps {
  lagna: Point
  planets: PlanetPlacement[]
}

export default function PlanetTable({ lagna, planets }: PlanetTableProps) {
  const rows = [
    {
      key: 'lagna',
      label: 'Lagna',
      sublabel: 'Ascendant',
      point: lagna,
      house: 1,
      retro: '—',
      highlight: true,
    },
    ...planets.map((p) => ({
      key: p.id,
      label: p.name,
      sublabel: p.sanskrit,
      point: p as Point,
      house: p.house,
      retro: retrogradeLabel(p.is_retrograde),
      highlight: false,
    })),
  ]

  return (
    <div>
      <p className="mb-2 text-sm font-medium text-ivory-100 sm:hidden">
        Scroll sideways to see nakshatra, house and retrograde.
      </p>
      <div
        className="overflow-x-auto rounded-2xl border border-ivory-200/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/60"
        role="group"
        tabIndex={0}
        aria-label="Planetary positions table, scrollable horizontally on narrow screens"
      >
        <table className="w-full min-w-[720px] text-left text-sm">
          <caption className="sr-only">Sidereal planetary positions</caption>
          <thead className="bg-navy-800 text-xs font-semibold uppercase tracking-wide text-gold-300">
            <tr>
              <th scope="col" className="sticky left-0 bg-navy-800 px-4 py-3">
                Body
              </th>
              <th scope="col" className="px-4 py-3">Sign</th>
              <th scope="col" className="px-4 py-3">Degree in sign</th>
              <th scope="col" className="px-4 py-3">Longitude</th>
              <th scope="col" className="px-4 py-3">Nakshatra</th>
              <th scope="col" className="px-4 py-3">Pada</th>
              <th scope="col" className="px-4 py-3">House</th>
              <th scope="col" className="px-4 py-3">Retrograde</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-ivory-200/10">
            {rows.map((row) => (
              <tr
                key={row.key}
                className={row.highlight ? 'bg-gold-500/10' : 'bg-navy-900/40 even:bg-navy-900/60'}
              >
                <th
                  scope="row"
                  className={
                    row.highlight
                      ? 'sticky left-0 bg-gold-500/10 px-4 py-3 font-semibold text-gold-200'
                      : 'sticky left-0 bg-navy-900/40 px-4 py-3 font-medium text-ivory-50 even:bg-navy-900/60'
                  }
                >
                  {row.label}
                  <span className="block text-xs font-normal text-ivory-200/50">{row.sublabel}</span>
                </th>
                <td className="px-4 py-3">
                  {row.point.sign.name} <span className="text-ivory-200/50">({row.point.sign.sanskrit})</span>
                </td>
                <td className="px-4 py-3 tabular-nums">{row.point.degree_in_sign_dms}</td>
                <td className="px-4 py-3 tabular-nums text-ivory-200/70">{row.point.longitude_dms}</td>
                <td className="px-4 py-3">{row.point.nakshatra.name}</td>
                <td className="px-4 py-3 tabular-nums">{row.point.nakshatra.pada}</td>
                <td className="px-4 py-3 tabular-nums">{row.house}</td>
                <td className="px-4 py-3">{row.retro}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
