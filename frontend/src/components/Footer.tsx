import { appConfig } from '../config.ts'

export default function Footer() {
  return (
    <footer className="border-t border-ivory-200/10 bg-navy-950">
      <div className="mx-auto max-w-6xl px-5 py-10 text-sm text-ivory-200/60 sm:px-8">
        <p className="max-w-3xl leading-relaxed">
          Astronomical positions are computed with established ephemeris algorithms. Astrological
          interpretations reflect traditional Jyotish beliefs; they are not scientifically proven to predict
          individual life events and are not a substitute for professional medical, financial, or legal advice.
        </p>
        <nav aria-label="Legal" className="mt-6 flex flex-wrap gap-x-6 gap-y-2 text-ivory-200/70">
          <a
            href={appConfig.sourceUrl}
            className="font-semibold text-gold-300 underline underline-offset-4 hover:text-ivory-50"
          >
            Source code (AGPL-3.0)
          </a>
          <a href="#/privacy" className="transition hover:text-gold-300">
            Privacy Notice
          </a>
          <a href="#/terms" className="transition hover:text-gold-300">
            Terms of Use
          </a>
        </nav>
        <p className="mt-4 text-ivory-200/40">
          © {new Date().getFullYear()} {appConfig.name}. Licensed under GNU AGPL version 3 only. No warranty.
        </p>
      </div>
    </footer>
  )
}
