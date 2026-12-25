interface FeatureCardProps {
  title: string
  description: string
  icon: string
  available?: boolean
}

export default function FeatureCard({ title, description, icon, available = false }: FeatureCardProps) {
  return (
    <article className="group relative rounded-2xl border border-ivory-200/10 bg-navy-900/60 p-6 transition hover:border-gold-500/40 hover:bg-navy-800/60">
      <span
        className={`absolute right-4 top-4 rounded-full px-2.5 py-0.5 text-xs font-medium ${
          available ? 'bg-emerald-400/15 text-emerald-300' : 'bg-gold-500/10 text-gold-300'
        }`}
      >
        {available ? 'Available' : 'Coming soon'}
      </span>
      <div
        className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-gold-500/15 text-xl text-gold-300"
        aria-hidden="true"
      >
        {icon}
      </div>
      <h3 className="font-display text-xl font-semibold text-ivory-50">{title}</h3>
      <p className="mt-2 text-sm leading-relaxed text-ivory-200/70">{description}</p>
    </article>
  )
}
