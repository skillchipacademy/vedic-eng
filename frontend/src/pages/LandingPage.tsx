import FeatureCard from '../components/FeatureCard.tsx'
import Footer from '../components/Footer.tsx'
import Header from '../components/Header.tsx'
import Logo from '../components/Logo.tsx'
import { appConfig } from '../config.ts'

const features = [
  {
    icon: '✦',
    title: 'Vedic Kundli',
    description:
      'Birth chart in the North Indian style with sidereal planetary positions using the Lahiri Ayanamsa.',
    available: true,
  },
  {
    icon: '☾',
    title: 'Rashi, Lagna & Nakshatra',
    description: 'Moon sign, ascendant, birth star and pada derived from precise astronomical calculations.',
    available: true,
  },
  {
    icon: '◷',
    title: 'Vimshottari Dasha',
    description:
      'Mahadasha, Antardasha and Pratyantardasha timelines computed deterministically from the Moon’s position.',
    available: true,
  },
  {
    icon: '❖',
    title: 'Traditional interpretations',
    description:
      'Rule-based readings drawn from classical Jyotish texts, with sources shown only where verified.',
  },
  {
    icon: '✧',
    title: 'AI astrologer',
    description:
      'Ask questions about your chart. Answers are grounded in your calculated data.',
  },
  {
    icon: '⎙',
    title: 'Saved charts & PDF reports',
    description: 'Securely save Kundlis to your account and download printable reports.',
  },
]

export default function LandingPage() {
  return (
    <div className="min-h-screen">
      <div className="celestial-bg">
        <Header />

        <section className="relative mx-auto max-w-6xl px-5 pb-24 pt-14 text-center sm:px-8 sm:pt-20">
          <div className="mx-auto mb-8 flex h-20 w-20 items-center justify-center text-gold-400">
            <Logo className="h-20 w-20 drop-shadow-[0_0_24px_rgba(212,169,63,0.35)]" />
          </div>
          <h1 className="font-display text-5xl font-semibold leading-tight text-ivory-50 sm:text-6xl lg:text-7xl">
            {appConfig.name}
          </h1>
          <p className="mt-4 font-display text-2xl italic text-gold-300 sm:text-3xl">{appConfig.tagline}</p>
          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-ivory-200/80 sm:text-lg">
            A modern Vedic astrology platform that pairs precise astronomical calculations with clearly
            labelled traditional Jyotish interpretations.
          </p>
          <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
            <a
              href="#/kundli"
              className="w-full rounded-full bg-gold-500 px-8 py-3 font-medium text-navy-950 transition hover:bg-gold-400 sm:w-auto"
            >
              Generate Kundli
            </a>
            <a
              href="#features"
              className="w-full rounded-full border border-gold-500/50 px-8 py-3 font-medium text-gold-300 transition hover:bg-gold-500/10 sm:w-auto"
            >
              Explore features
            </a>
          </div>
        </section>
      </div>

      <main>
        <section id="features" className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
          <h2 className="text-center font-display text-4xl font-semibold text-ivory-50">What we are building</h2>
          <p className="mx-auto mt-3 max-w-2xl text-center text-ivory-200/70">
            Features are being released in stages. Items marked “Coming soon” are not active yet.
          </p>
          <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {features.map((feature) => (
              <FeatureCard key={feature.title} {...feature} />
            ))}
          </div>
        </section>

        <section id="approach" className="bg-ivory-50 text-navy-900">
          <div className="mx-auto grid max-w-6xl gap-10 px-5 py-20 sm:px-8 md:grid-cols-2">
            <div>
              <h2 className="font-display text-4xl font-semibold">Calculation and interpretation, kept apart</h2>
              <p className="mt-4 leading-relaxed text-navy-800/80">
                We clearly separate what can be verified from what is traditional belief, so you always know
                what you are reading.
              </p>
            </div>
            <div className="space-y-6">
              <div className="rounded-2xl border border-navy-900/10 bg-white p-6 shadow-sm">
                <h3 className="font-display text-xl font-semibold text-navy-900">Astronomical calculations</h3>
                <p className="mt-2 text-sm leading-relaxed text-navy-800/80">
                  Planetary positions, ascendant and nakshatra boundaries are computed with the Swiss Ephemeris
                  and deterministic algorithms — never by an AI model.
                </p>
              </div>
              <div className="rounded-2xl border border-gold-600/30 bg-ivory-100 p-6 shadow-sm">
                <h3 className="font-display text-xl font-semibold text-navy-900">Traditional interpretations</h3>
                <p className="mt-2 text-sm leading-relaxed text-navy-800/80">
                  Readings reflect classical Jyotish beliefs, cite sources only when verified, and are not
                  guarantees of future events.
                </p>
              </div>
            </div>
          </div>
        </section>

      </main>

      <Footer />
    </div>
  )
}
