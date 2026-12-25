import type { ReactNode } from 'react'

import LegalPage from '../components/LegalPage.tsx'
import { appConfig } from '../config.ts'

const LAST_UPDATED = '23 October 2026'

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
      <Section title="Who this notice covers">
        <p>
          This notice is provided by the operator of {appConfig.name} (contact:{' '}
          <span className="font-medium text-gold-300">{appConfig.supportEmail}</span>). It applies to this
          website and its API, and describes the current implementation of the service. It does not cover
          any third-party site you may reach by following a link away from this one.
        </p>
      </Section>

      <Section title="What you provide">
        <p>
          To generate a chart, you enter a birth date, birth time, and birthplace (either chosen from the
          birthplace search or entered as latitude, longitude and time zone directly). An optional name may
          also be entered; if provided, it is included in the chart shown back to you, and nowhere else.
        </p>
        <p>
          No account, email address, or payment information is collected anywhere on this site.
        </p>
      </Section>

      <Section title="How this information is transmitted and used">
        <p>
          On the public website, submitting the birth details form sends them over an encrypted (HTTPS)
          connection to this site&rsquo;s own calculation API on the same domain — never to a third-party
          server. The server
          uses them only to compute planetary positions, the ascendant, Nakshatra and (if requested)
          Vimshottari Dasha periods with the Swiss Ephemeris calculation library, and returns the result to
          your browser in the same response.
        </p>
        <p>
          Birth date, birth time and location are processed only in the server&rsquo;s memory for the
          duration of that one request. As implemented today, this service has no database and does not
          write birth details to disk, a log file, or any storage system; they exist only until the response
          is sent and are then discarded. If a future version of this service adds persistent storage (for
          example, saved charts behind a login), this notice will be updated first and that feature will be
          described here before it is enabled.
        </p>
        <p>
          The traditional-interpretation panel shown alongside your chart never receives your birth date,
          time or location: the browser sends it only the already-calculated chart positions (signs, houses
          and Nakshatra numbers), and the server rejects any request that includes birth details on that
          endpoint.
        </p>
        <p>
          If you use the birthplace search box, the text you type is sent to this site&rsquo;s own API and
          matched against a local, offline copy of the GeoNames place database used by this service. It
          is never sent to Google, any mapping provider, or any other external geocoding service, and the
          search text itself is not logged.
        </p>
      </Section>

      <Section title="What the server logs">
        <p>
          Application error handling logs only the type of an unexpected error (for example,
          &ldquo;ValueError&rdquo;) for diagnostic purposes; it never logs request contents, so birth
          details never appear in application logs. Every chart and interpretation response is also marked
          so browsers and intermediate caches do not store it.
        </p>
        <p>
          The web server keeps two separate logs. Only the access log shortens client addresses.
        </p>
        <p>
          The access log is kept for abuse detection and troubleshooting. It records the request method,
          the path (for example{' '}
          <code className="rounded bg-navy-900/60 px-1.5 py-0.5">/api/v1/kundli/generate</code>, never the
          data inside it), the response status and timing, and a shortened client address. An IPv4 address
          is shortened by replacing its last number with 0. An IPv6 address is shortened to its first three
          groups. Query strings, request bodies, birth details and any username are left out of this log.
        </p>
        <p>
          The error log records server problems. Once beta sign-in is enabled, a failed sign-in may record
          the full client IP address and the username that was attempted, together with the time and the
          request line. The password is left out of that entry. A successful sign-in is left out of the
          error log. A request rejected for sending too many requests is recorded only in the access log,
          with the shortened address.
        </p>
        <p>
          Both logs follow the same retention rule on this server: Nginx rotates them daily, keeps 14
          earlier daily copies, and then deletes the oldest copy. An entry remains for about 14 days after
          the day it was written.
        </p>
      </Section>

      <Section title="Cookies, accounts and analytics">
        <p>
          This site does not use cookies, browser local storage, session storage, analytics scripts,
          advertising pixels, or any other tracking technology. It loads no fonts, scripts, or images from
          any other domain. There is currently no user account system; nothing about you is remembered
          between visits.
        </p>
        <p>
          If an invite-only beta is enabled in the future, testers will sign in with a username and
          password over HTTPS so that preliminary interpretations can be shown only to invited testers. That
          sign-in is handled by the web server, not by a cookie or token read by this site&rsquo;s own code,
          and is described in the Beta Terms if you have been invited to participate.
        </p>
      </Section>

      <Section title="Sharing with third parties">
        <p>
          Birth details are not shared with, or transmitted to, any third party, advertiser, analytics
          provider, or external geocoding or AI service. The site does link elsewhere, and only if you
          click: GeoNames attribution for the offline place database (CC BY 4.0), the Creative Commons
          license page, and Internet Archive scans of cited source pages.
        </p>
      </Section>

      <Section title="Entering someone else's birth details">
        <p>
          If you generate a chart using another person&rsquo;s birth details, please do so only with their
          knowledge and consent (or, for a minor, a parent or guardian&rsquo;s consent). Treat printed or
          saved copies of a chart the same way you would any other personal information.
        </p>
      </Section>

      <Section title="Your rights and how to reach us">
        <p>
          Because birth details are not stored, there is generally nothing on our systems to access,
          correct or delete after you close the page. If you have questions about this notice, or believe
          this description does not match what the service actually does, contact{' '}
          <span className="font-medium text-gold-300">{appConfig.supportEmail}</span>.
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
