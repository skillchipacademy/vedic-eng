import type { HousePlacement, PlanetPlacement } from '../../types/kundli.ts'

/**
 * North Indian (diamond) Rashi chart.
 *
 * House positions are fixed on the page: house 1 is always the centre-top
 * diamond, and houses 2-12 follow counter-clockwise around it. This layout
 * never changes. Only the *sign number* shown in each house rotates with
 * the Lagna (via the `houses` prop) -- the geometry below contains no
 * planetary data and no hardcoded chart positions.
 */

const SIZE = 600
const SIGN_FONT = 18
const LABEL_FONT = 20
const ASC_FONT = 17

interface HouseGeometry {
  points: string
  /** Centre of the label block for this house, biased away from the sign number. */
  labelCenter: [number, number]
  signAt: [number, number]
  /** Max label columns before wrapping to a new row (diamonds are wider). */
  columns: number
}

// Coordinates are an exact 1.5x scale of the original 400px layout (kept for
// continuity): house 1 is the centre-top diamond; houses 2-12 proceed
// counter-clockwise. Houses 1, 4, 7, 10 (the "diamond" quadrant houses) get
// 3 label columns because they have more floor space; the triangular
// houses get 2.
const GEOMETRY: Record<number, HouseGeometry> = {
  1: { points: '300,0 450,150 300,300 150,150', labelCenter: [300, 132], signAt: [300, 273], columns: 3 },
  2: { points: '0,0 300,0 150,150', labelCenter: [150, 51], signAt: [150, 129], columns: 2 },
  3: { points: '0,0 150,150 0,300', labelCenter: [54, 150], signAt: [126, 156], columns: 2 },
  4: { points: '0,300 150,150 300,300 150,450', labelCenter: [138, 300], signAt: [273, 306], columns: 3 },
  5: { points: '0,300 150,450 0,600', labelCenter: [54, 450], signAt: [126, 456], columns: 2 },
  6: { points: '0,600 150,450 300,600', labelCenter: [150, 552], signAt: [150, 483], columns: 2 },
  7: { points: '300,600 150,450 300,300 450,450', labelCenter: [300, 468], signAt: [300, 339], columns: 3 },
  8: { points: '300,600 450,450 600,600', labelCenter: [450, 552], signAt: [450, 483], columns: 2 },
  9: { points: '600,600 450,450 600,300', labelCenter: [546, 450], signAt: [474, 456], columns: 2 },
  10: { points: '600,300 450,450 300,300 450,150', labelCenter: [462, 300], signAt: [327, 306], columns: 3 },
  11: { points: '600,300 450,150 600,0', labelCenter: [546, 150], signAt: [474, 156], columns: 2 },
  12: { points: '600,0 450,150 300,0', labelCenter: [450, 51], signAt: [450, 129], columns: 2 },
}

interface ChartLabel {
  key: string
  text: string
  retrograde: boolean
  isAscendant: boolean
}

interface NorthIndianChartProps {
  houses: HousePlacement[]
  planets: PlanetPlacement[]
}

export default function NorthIndianChart({ houses, planets }: NorthIndianChartProps) {
  const byId = new Map(planets.map((p) => [p.id, p]))
  const lagnaSign = houses.find((h) => h.number === 1)?.sign

  return (
    <svg
      viewBox={`-6 -6 ${SIZE + 12} ${SIZE + 12}`}
      className="h-auto w-full"
      role="img"
      aria-labelledby="kundli-chart-title"
      aria-describedby="kundli-chart-desc"
    >
      <title id="kundli-chart-title">
        North Indian Rashi chart{lagnaSign ? ` with ${lagnaSign.name} Lagna` : ''}
      </title>
      <desc id="kundli-chart-desc">
        A diamond-shaped chart with twelve houses. The small number in each house is its zodiac sign (1 Aries
        through 12 Pisces). Planet abbreviations are listed inside the house they occupy. &quot;Asc&quot; marks
        the Ascendant; a superscript R marks an apparently retrograde planet.
      </desc>

      <rect x="0" y="0" width={SIZE} height={SIZE} rx="8" className="fill-ivory-50" />
      {/* Outer frame, thicker than the internal dividers for a traditional look. */}
      <rect
        x="1"
        y="1"
        width={SIZE - 2}
        height={SIZE - 2}
        rx="7"
        className="fill-none stroke-navy-800"
        strokeWidth="3"
      />

      {houses.map((house) => {
        const geo = GEOMETRY[house.number]
        const isLagna = house.number === 1
        const labels: ChartLabel[] = []
        if (isLagna) labels.push({ key: 'asc', text: 'Asc', retrograde: false, isAscendant: true })
        for (const id of house.planets) {
          const planet = byId.get(id)
          if (planet) {
            labels.push({
              key: id,
              text: planet.abbreviation,
              retrograde: planet.is_retrograde === true && id !== 'rahu' && id !== 'ketu',
              isAscendant: false,
            })
          }
        }

        const columns = Math.min(geo.columns, Math.max(1, labels.length)) || geo.columns
        const rowCount = Math.ceil(labels.length / columns) || 1
        const colGap = 46
        const rowGap = 30
        const startY = geo.labelCenter[1] - ((rowCount - 1) * rowGap) / 2

        return (
          <g key={house.number} data-house={house.number} data-sign={house.sign.number}>
            <polygon
              points={geo.points}
              className={isLagna ? 'fill-gold-500/10 stroke-gold-600' : 'fill-transparent stroke-gold-600/70'}
              strokeWidth={isLagna ? 2.5 : 1.5}
              strokeLinejoin="round"
            />
            <text
              x={geo.signAt[0]}
              y={geo.signAt[1]}
              textAnchor="middle"
              dominantBaseline="middle"
              fontSize={SIGN_FONT}
              className="pointer-events-none select-none fill-navy-700/70 font-semibold"
            >
              {house.sign.number}
            </text>
            {labels.map((label, i) => {
              const row = Math.floor(i / columns)
              const inRow = Math.min(columns, labels.length - row * columns)
              const col = i % columns
              const x = geo.labelCenter[0] + (col - (inRow - 1) / 2) * colGap
              const y = startY + row * rowGap
              return (
                <text
                  key={label.key}
                  x={x}
                  y={y}
                  textAnchor="middle"
                  dominantBaseline="middle"
                  fontSize={label.isAscendant ? ASC_FONT : LABEL_FONT}
                  className={
                    label.isAscendant
                      ? 'pointer-events-none select-none fill-gold-600 font-bold uppercase tracking-wide'
                      : 'pointer-events-none select-none fill-navy-900 font-bold'
                  }
                >
                  {label.text}
                  {label.retrograde && (
                    <tspan fontSize={LABEL_FONT * 0.55} dy={-LABEL_FONT * 0.3}>
                      R
                    </tspan>
                  )}
                </text>
              )
            })}
          </g>
        )
      })}
    </svg>
  )
}
