import type { ReactNode } from 'react'

import LegalPage from '../components/LegalPage.tsx'
import { appConfig } from '../config.ts'

const LAST_UPDATED = '25 December 2026'

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <h2 className="font-display text-2xl font-semibold text-ivory-50">{title}</h2>
      <div className="mt-3 space-y-3 text-sm leading-relaxed text-ivory-200/80 sm:text-base">{children}</div>
    </section>
  )
}

export default function PrivacyPage() {
  return (
    <LegalPage
      title="Privacy Notice"
      intro={<p>Last updated: {LAST_UPDATED}. This notice describes how {appConfig.name} handles the information you provide to generate a Vedic astrology chart.</p>}
    >
      <Section title="Free public access">
        <p>
          Anyone can use {appConfig.name} and its API without an account, login or payment.
          This notice covers vedic-astro.skillchipacademy.com. External sites have their own privacy policies.
        </p>
      </Section>

      <Section title="Your birth details and chart">
        <p>
          You enter a birth date, birth time, and birthplace or coordinates and time zone. You can leave
          the name blank. Only enter another person’s details with permission, including permission from
          a parent or guardian for a minor.
        </p>
        <p>
          Your browser sends these details over HTTPS to our calculation API. It computes your chart
          and requested Dasha periods in memory. The interpretation request uses calculated chart
          positions. We do not save birth details or charts in a user database. API responses instruct
          browsers and proxies not to cache them. Printed or downloaded copies remain under your control.
        </p>
        <p>
          Birthplace searches send your search text to our API. We search a local, offline copy of the
          GeoNames place database. We do not send birth details or queries to external mapping,
          advertising, analytics or AI services.
        </p>
      </Section>

      <Section title="Server logs and retention">
        <p>
          We use IP addresses to limit requests and logs to diagnose problems and detect abuse.
          The access log records a shortened client address (IPv4 /24 or IPv6 /48 where available),
          time, method, path, protocol, status, response size and duration. It excludes query strings
          and request bodies. Please keep personal details out of URL paths.
        </p>
        <p>
          Server errors may record your full IP address and the request line, including search queries.
          The application’s unexpected-error handler records the exception type without the submitted
          birth details. The web server checks logs daily and keeps up to 14 rotated copies of each
          access and error log. Empty logs are skipped, so records can last longer than 14 days.
        </p>
      </Section>

      <Section title="Cookies and external links">
        <p>
          This site does not use cookies, browser local storage, session storage, analytics or
          advertising trackers. Following a link to GitHub, GeoNames, Creative Commons or a cited
          source connects you to that site.
        </p>
      </Section>

      <Section title="Contact and privacy requests">
        <p>
          For questions or requests about your information, email{' '}
          <a className="text-gold-300 underline" href={`mailto:${appConfig.supportEmail}`}>{appConfig.supportEmail}</a>.
          Your message and address will reach our Gmail inbox. Please omit birth details and charts.
        </p>
      </Section>

      <Section title="Changes to this notice">
        <p>
          If how this service handles your information changes — for example, if saved charts or an account
          system are introduced — this notice will be updated and the date above will change accordingly.
        </p>
      </Section>
    </LegalPage>
  )
}
