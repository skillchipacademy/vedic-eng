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

export default function TermsPage() {
  return (
    <LegalPage
      title="Terms of Use"
      intro={<p>Last updated: {LAST_UPDATED}. These terms cover use of {appConfig.name}.</p>}
    >
      <Section title="Free public access">
        <p>
          The website and API are free to use without an account, login or payment. We limit requests
          to keep the service available. Availability and features may change. Please respect these
          limits and avoid disrupting other users.
        </p>
        <p>
          Only enter someone else’s birth details with their consent or, for a minor, the consent
          of a parent or guardian. See the <a className="underline" href="#/privacy">Privacy Notice</a>
          for details about processing and logs.
        </p>
      </Section>

      <Section title="Traditional interpretations">
        <p>
          Only complete categories of source-checked interpretations are eligible for display.
          Unverified interpretations are disabled. A chart may have no interpretation text.
          Checking a passage against a traditional source does not establish scientific accuracy.
        </p>
      </Section>

      <Section title="Not professional advice">
        <p>
          Astronomical calculations (planetary positions, the ascendant, Nakshatra and Dasha periods) are
          deterministic outputs of established astronomical algorithms and the Swiss Ephemeris library.
          Astrological interpretations attached to them reflect traditional Jyotish belief systems. Neither
          is a scientifically validated prediction of future events, and nothing on this site is, or should
          be treated as, medical, legal, financial, psychological, or relationship advice, or a substitute
          for a qualified professional in any of those fields. Do not make a medical, legal, financial, or
          other significant life decision solely on the basis of content from this site.
        </p>
      </Section>

      <Section title="Accuracy depends on your inputs and on historical records">
        <p>
          Results depend on the accuracy of the birth date, time and place you enter. A birth time that is
          off by even a few minutes can shift the ascendant, house boundaries, and Dasha timing. Historical
          time zone and daylight-saving records (used to convert a local birth time to astronomical time)
          can themselves be uncertain for some dates and locations, and the birthplace search uses
          third-party geographic data (GeoNames) that may list approximate, outdated or incorrectly matched
          coordinates for a given place name. The sidereal zodiac convention (Lahiri ayanamsa) used here is
          one of several traditions in use; a different convention would shift results.
        </p>
      </Section>

      <Section title="Software license">
        <p>
          The software is available under the GNU Affero General Public License version 3 only.
          The <a className="underline" href={appConfig.sourceUrl}>corresponding source</a> includes
          the license and third-party notices. These service terms do not limit your software license rights.
        </p>
      </Section>

      <Section title="No guarantees; limitation of liability">
        <p>
          We make no guarantee about the accuracy, completeness, reliability, or suitability of any
          calculation or interpretation for any particular purpose. To the fullest extent permitted by law,
          the service is provided without warranties of any kind, and the operator is not liable for any
          decision made, or outcome experienced, in reliance on content from this site.
        </p>
      </Section>

      <Section title="Changes and support">
        <p>
          We will update the date above when these terms change. For help, email{' '}
          <a className="text-gold-300 underline" href={`mailto:${appConfig.supportEmail}`}>{appConfig.supportEmail}</a>.
        </p>
      </Section>
    </LegalPage>
  )
}
