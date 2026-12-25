interface LogoProps {
  className?: string
}

export default function Logo({ className = 'h-9 w-9' }: LogoProps) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <circle cx="32" cy="32" r="22" fill="none" stroke="currentColor" strokeWidth="1.5" opacity="0.45" />
      <circle cx="32" cy="32" r="29" fill="none" stroke="currentColor" strokeWidth="0.75" opacity="0.25" />
      <path d="M32 12 L36.5 27.5 L52 32 L36.5 36.5 L32 52 L27.5 36.5 L12 32 L27.5 27.5 Z" fill="currentColor" />
      <circle cx="32" cy="32" r="3.5" className="fill-navy-900" />
      <circle cx="54" cy="18" r="2" fill="currentColor" opacity="0.8" />
    </svg>
  )
}
