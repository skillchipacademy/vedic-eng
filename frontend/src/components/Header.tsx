import { appConfig } from '../config.ts'
import Logo from './Logo.tsx'

export default function Header() {
  return (
    <header className="relative z-10">
      <nav className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5 sm:px-8">
        <a href="#/" className="flex items-center gap-3 text-gold-400">
          <Logo />
          <span className="font-display text-2xl font-semibold tracking-wide text-ivory-50">
            {appConfig.name}
          </span>
        </a>
        <div className="flex items-center gap-6 text-sm text-ivory-200/80 md:gap-8">
          <a href="#features" className="hidden transition hover:text-gold-300 md:inline">
            Features
          </a>
          <a href="#approach" className="hidden transition hover:text-gold-300 md:inline">
            Our approach
          </a>
          <a
            href="#/kundli"
            className="rounded-full border border-gold-500/50 px-4 py-1.5 text-gold-300 transition hover:bg-gold-500/10"
          >
            Generate Kundli
          </a>
        </div>
      </nav>
    </header>
  )
}
