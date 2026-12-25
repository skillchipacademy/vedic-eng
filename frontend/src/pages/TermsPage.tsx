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

export default function TermsPage() {
  return (
    <LegalPage
      title="Beta Terms of Use"
      intro={
        <p>
          Last updated: {LAST_UPDATED}. These terms apply while {appConfig.name} is offered as an
          experimental, pre-release beta. By using the service you agree to the points below; if a future
          general-availability release replaces the beta, separate terms will apply instead.
        </p>
      }
    >
      <Section title="This is an experimental, pre-release service">
        <p>
          {appConfig.name} is under active development and is offered on a beta, invitation-limited basis.
          Features, calculations, interpretation content and this page may change, be added, be removed, or
          be taken offline at any time, including without advance notice, as the service is refined.
        </p>
        <p>
          The service is provided on an &ldquo;as is&rdquo; and &ldquo;as available&rdquo; basis, with no
          guarantee of uptime, response time, or that any particular feature will remain available or be
          completed. We do not guarantee the beta will be free of defects.
        </p>
      </Section>

      <Section title="Astrological interpretations are preliminary and may contain errors">
        <p>
          Traditional-interpretation text on this site is drawn from classical Jyotish sources and is
          tagged with a verification status. Only interpretations that a qualified human reviewer has
          checked against a cited source, in a complete category, are shown outside an authorized beta
          preview. Where an authorized beta preview is enabled for invited testers, additional
          interpretations marked &ldquo;unverified&rdquo; may also be shown, clearly labelled as a
          preliminary beta preview; these have not yet been independently checked against their cited
          source and may be incomplete, mistranscribed, or otherwise inaccurate. Disputed or rejected
          interpretations are never shown, in beta or otherwise.
        </p>
        <p>
          Some source citations rely on AI-assisted transcription of a 19th-century printed English
          translation, which has not had independent human review beyond the verification process described
          above. Headings and wording may differ slightly from the original printed edition.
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

      <Section title="Beta access, if invited">
        <p>
          If you are given a personal sign-in to an authorized beta preview, it is for your individual use
          only, must not be shared, and may be suspended or revoked at any time, including without cause.
          You are responsible for keeping your credentials confidential. If you enter another person&rsquo;s
          birth details, you confirm you have their consent (or a parent or guardian&rsquo;s consent for a
          minor) to do so; see the Privacy Notice for how that information is handled.
        </p>
        <p>We recommend this service only be used by, or on behalf of, someone 18 years of age or older.</p>
      </Section>

      <Section title="No guarantees; limitation of liability">
        <p>
          We make no guarantee about the accuracy, completeness, reliability, or suitability of any
          calculation or interpretation for any particular purpose. To the fullest extent permitted by law,
          the service is provided without warranties of any kind, and the operator is not liable for any
          decision made, or outcome experienced, in reliance on content from this site.
        </p>
      </Section>

      <Section title="Changes to the service and these terms">
        <p>
          Because this is a beta, these terms, the feature set, and interpretation availability may change
          as development continues. Material changes will be reflected on this page with an updated date
          above. Continued use of the service after a change takes effect means you accept the updated
          terms.
        </p>
      </Section>

      <Section title="Contact">
        <p>
          Questions about these terms, or about participating in the beta, can be sent to{' '}
          <span className="font-medium text-gold-300">{appConfig.supportEmail}</span>.
        </p>
      </Section>
    </LegalPage>
  )
}
