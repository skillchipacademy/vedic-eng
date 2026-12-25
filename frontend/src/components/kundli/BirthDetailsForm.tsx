import { useId, useMemo, useRef, useState, type FormEvent, type KeyboardEvent, type ReactNode } from 'react'

import BirthplaceSearch, { placeLabel } from '../places/BirthplaceSearch.tsx'
import type { ApiErrorDetail } from '../../types/api.ts'
import type { AmbiguityResolution, KundliRequest, NodeType } from '../../types/kundli.ts'
import type { PlaceMatch } from '../../types/places.ts'

export interface BirthFormValues {
  name: string
  place_name: string
  birth_date: string
  birth_time: string
  latitude: string
  longitude: string
  timezone: string
  node_type: NodeType
}

export type FieldErrors = Partial<Record<keyof BirthFormValues, string>>

export const MIN_DATE = '1800-01-01'
export const MAX_DATE = '2100-12-31'

const INITIAL: BirthFormValues = {
  name: '',
  place_name: '',
  birth_date: '',
  birth_time: '',
  latitude: '',
  longitude: '',
  timezone: 'Asia/Kolkata',
  node_type: 'mean',
}

const COMMON_TIMEZONES = [
  'Asia/Kolkata',
  'Asia/Kathmandu',
  'Asia/Dhaka',
  'Asia/Colombo',
  'Asia/Dubai',
  'Asia/Singapore',
  'Europe/London',
  'America/New_York',
  'America/Los_Angeles',
  'Australia/Sydney',
  'UTC',
]

function timezoneOptions(): string[] {
  const intl = Intl as unknown as { supportedValuesOf?: (key: string) => string[] }
  const all = intl.supportedValuesOf?.('timeZone') ?? []
  return Array.from(new Set([...COMMON_TIMEZONES, ...all]))
}

function parseCoordinate(raw: string): number | null {
  if (!/^\s*[-+]?\d+(\.\d+)?\s*$/.test(raw)) return null
  return Number(raw)
}

/** Keep GeoNames precision without trailing zeros or binary-float noise. */
function formatCoordinate(value: number): string {
  if (!Number.isFinite(value)) return ''
  const trimmed = value.toFixed(6).replace(/\.?0+$/, '')
  return trimmed === '' || trimmed === '-' || trimmed === '-0' ? '0' : trimmed
}

const INDIA_TIME_ZONES = new Set(['Asia/Kolkata', 'Asia/Calcutta'])

export type HistoricalTimeNotice = 'indian_before_1955' | 'before_1970'

/**
 * Non-blocking notice about civil-time history. This does not change the
 * time zone sent to the API or how that zone is resolved.
 * An Indian birthplace is a selected place in India, or, when no place is
 * selected, the modern Indian IANA zones.
 */
export function historicalTimeNotice(
  birthDate: string,
  timezone: string,
  countryCode: string | null,
): HistoricalTimeNotice | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(birthDate)) return null
  const indian =
    countryCode !== null ? countryCode.toUpperCase() === 'IN' : INDIA_TIME_ZONES.has(timezone.trim())
  if (indian && birthDate < '1955-01-01') return 'indian_before_1955'
  if (birthDate < '1970-01-01') return 'before_1970'
  return null
}

const HISTORICAL_NOTICE_TEXT: Record<HistoricalTimeNotice, string> = {
  before_1970:
    'Birth dates before 1970: IANA time zone rules are less reliable for many places, and the civil time used for the chart may not match the local clock of that year. This note does not block Kundli generation.',
  indian_before_1955:
    'Indian birthplaces before 1955: Asia/Kolkata does not represent earlier Indian local time standards such as Bombay Time, Calcutta Time, Madras Time, or local mean time. If the birth record used one of those, adjust the clock time. This note does not block Kundli generation.',
}

// Field order also used to focus the first invalid field for keyboard users.
export const FIELD_ORDER: (keyof BirthFormValues)[] = [
  'name',
  'birth_date',
  'birth_time',
  'latitude',
  'longitude',
  'timezone',
  'node_type',
]

export function validateBirthForm(v: BirthFormValues): FieldErrors {
  const errors: FieldErrors = {}
  if (!v.name.trim()) errors.name = 'Please enter a name.'
  if (!v.birth_date) errors.birth_date = 'Please enter the date of birth.'
  else if (v.birth_date < MIN_DATE || v.birth_date > MAX_DATE)
    errors.birth_date = 'Please enter a date between 1 Jan 1800 and 31 Dec 2100.'
  if (!v.birth_time) errors.birth_time = 'Please enter the exact birth time (24-hour clock).'
  const lat = parseCoordinate(v.latitude)
  if (lat === null) errors.latitude = 'Enter latitude as a decimal number, e.g. 28.6139 for New Delhi.'
  else if (Math.abs(lat) > 89.9) errors.latitude = 'Latitude must be between -89.9 and 89.9 degrees.'
  const lon = parseCoordinate(v.longitude)
  if (lon === null) errors.longitude = 'Enter longitude as a decimal number, e.g. 77.2090 for New Delhi.'
  else if (Math.abs(lon) > 180) errors.longitude = 'Longitude must be between -180 and 180 degrees.'
  if (!v.timezone.trim()) errors.timezone = 'Please enter the IANA time zone of the birthplace.'
  return errors
}

export function toKundliRequest(v: BirthFormValues, ambiguity?: AmbiguityResolution): KundliRequest {
  return {
    name: v.name.trim(),
    birth_date: v.birth_date,
    birth_time: v.birth_time,
    latitude: Number(v.latitude),
    longitude: Number(v.longitude),
    timezone: v.timezone.trim(),
    ...(v.place_name.trim() ? { place_name: v.place_name.trim() } : {}),
    ...(ambiguity ? { ambiguous_time_resolution: ambiguity } : {}),
    settings: { node_type: v.node_type },
  }
}

interface FieldProps {
  id: string
  label: ReactNode
  hint?: string
  error?: string
  children: ReactNode
}

function Field({ id, label, hint, error, children }: FieldProps) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ivory-100">
        {label}
      </label>
      {children}
      {hint && !error && (
        <p id={`${id}-hint`} className="mt-1 text-xs text-ivory-200/50">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} role="alert" className="mt-1 text-xs text-rose-300">
          {error}
        </p>
      )}
    </div>
  )
}

const inputClass =
  'w-full rounded-xl border border-ivory-200/15 bg-navy-950/60 px-3.5 py-2.5 text-ivory-50 placeholder:text-ivory-200/30 focus-visible:border-gold-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/40 aria-[invalid=true]:border-rose-400'

const requiredMark = (
  <span aria-hidden="true" className="ml-0.5 text-gold-400">
    *
  </span>
)

export interface AmbiguityPrompt {
  message: string
  options: ApiErrorDetail[]
}

interface BirthDetailsFormProps {
  onSubmit: (request: KundliRequest) => void
  submitting: boolean
  serverFieldErrors: FieldErrors
  ambiguity: AmbiguityPrompt | null
  /** Called when a birth detail or calculation setting changes, so a previous chart can be cleared. */
  onInputChange?: () => void
}

export default function BirthDetailsForm({
  onSubmit,
  submitting,
  serverFieldErrors,
  ambiguity,
  onInputChange,
}: BirthDetailsFormProps) {
  const uid = useId()
  const [values, setValues] = useState<BirthFormValues>(INITIAL)
  const [errors, setErrors] = useState<FieldErrors>({})
  const [selectedPlace, setSelectedPlace] = useState<PlaceMatch | null>(null)
  const [searchReset, setSearchReset] = useState(0)
  const tzOptions = useMemo(timezoneOptions, [])
  const fieldRefs = useRef<Partial<Record<keyof BirthFormValues, HTMLElement | null>>>({})
  const selectedRef = useRef<PlaceMatch | null>(null)

  const shown: FieldErrors = { ...serverFieldErrors, ...errors }
  const id = (field: keyof BirthFormValues) => `${uid}-${field}`
  const aria = (field: keyof BirthFormValues) => ({
    id: id(field),
    'aria-invalid': shown[field] ? true : undefined,
    'aria-describedby': shown[field] ? `${id(field)}-error` : `${id(field)}-hint`,
  })
  const registerRef = (field: keyof BirthFormValues) => (el: HTMLElement | null) => {
    fieldRefs.current[field] = el
  }

  function update<K extends keyof BirthFormValues>(field: K, value: BirthFormValues[K]) {
    const dropsPlace = field === 'latitude' || field === 'longitude' || field === 'timezone'
    setValues((prev) => ({
      ...prev,
      [field]: value,
      // Coordinates no longer belong to the selected place, and there is no
      // separate name field in which to keep that label.
      ...(dropsPlace ? { place_name: '' } : {}),
    }))
    setErrors((prev) => ({ ...prev, [field]: undefined }))
    if (dropsPlace) {
      if (selectedRef.current) setSearchReset((n) => n + 1)
      selectedRef.current = null
      setSelectedPlace(null)
    }
    onInputChange?.()
  }

  /**
   * The user is editing the search text itself, not the coordinate fields.
   * A previously selected place no longer describes whatever they are now
   * typing, so its association is dropped immediately: the old city's
   * coordinates and time zone must never be carried over, silently, to a
   * place that has not actually been selected. The search box's own text is
   * left alone; only the fields it had filled in are cleared, and they stay
   * blank until either a new result is chosen or they are entered by hand.
   */
  function invalidateSelectionOnQueryEdit() {
    if (!selectedRef.current) return
    selectedRef.current = null
    setSelectedPlace(null)
    setValues((prev) => ({ ...prev, place_name: '', latitude: '', longitude: '', timezone: '' }))
    setErrors((prev) => ({
      ...prev,
      place_name: undefined,
      latitude: undefined,
      longitude: undefined,
      timezone: undefined,
    }))
    onInputChange?.()
  }

  function selectPlace(place: PlaceMatch) {
    selectedRef.current = place
    setSelectedPlace(place)
    setValues((prev) => ({
      ...prev,
      place_name: placeLabel(place),
      latitude: formatCoordinate(place.latitude),
      longitude: formatCoordinate(place.longitude),
      timezone: place.timezone,
    }))
    setErrors((prev) => ({
      ...prev,
      place_name: undefined,
      latitude: undefined,
      longitude: undefined,
      timezone: undefined,
    }))
    onInputChange?.()
  }

  function blockComboboxSubmit(event: KeyboardEvent<HTMLFormElement>) {
    const target = event.target
    if (event.key === 'Enter' && target instanceof HTMLElement && target.getAttribute('role') === 'combobox') {
      event.preventDefault()
    }
  }

  const timeNotice = historicalTimeNotice(
    values.birth_date,
    values.timezone,
    selectedPlace ? selectedPlace.country_code : null,
  )

  function submit(event: Pick<FormEvent, 'preventDefault'>, resolution?: AmbiguityResolution) {
    event.preventDefault()
    const found = validateBirthForm(values)
    setErrors(found)
    if (Object.keys(found).length === 0) {
      onSubmit(toKundliRequest(values, resolution))
      return
    }
    // Move keyboard/screen-reader focus to the first invalid field, in form order.
    const firstInvalid = FIELD_ORDER.find((field) => found[field])
    if (firstInvalid) fieldRefs.current[firstInvalid]?.focus()
  }

  return (
    <form onSubmit={(e) => submit(e)} onKeyDown={blockComboboxSubmit} noValidate className="space-y-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <Field id={id('name')} label={<>Name{requiredMark}</>} error={shown.name}>
            <input
              {...aria('name')}
              ref={registerRef('name')}
              className={inputClass}
              value={values.name}
              maxLength={100}
              autoComplete="name"
              required
              onChange={(e) => update('name', e.target.value)}
            />
          </Field>
        </div>
        <div className="min-w-0 sm:col-span-2">
          <BirthplaceSearch
            id={`${uid}-place-search`}
            label="Search for a birthplace"
            onSelect={selectPlace}
            onQueryChange={invalidateSelectionOnQueryEdit}
            resetSignal={searchReset}
            disabled={submitting}
          />
        </div>
        {selectedPlace && (
          <section
            aria-label="Selected birthplace"
            className="min-w-0 rounded-xl border border-gold-500/30 bg-gold-500/10 p-4 sm:col-span-2"
          >
            <p className="text-sm font-medium text-gold-200">Selected birthplace</p>
            <dl className="mt-3 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs text-ivory-200/60">City</dt>
                <dd className="text-ivory-50">{selectedPlace.name}</dd>
              </div>
              <div>
                <dt className="text-xs text-ivory-200/60">Region</dt>
                <dd className="text-ivory-50">{selectedPlace.admin1_name.trim() || 'Not specified'}</dd>
              </div>
              <div>
                <dt className="text-xs text-ivory-200/60">Country</dt>
                <dd className="text-ivory-50">{selectedPlace.country_name}</dd>
              </div>
              <div>
                <dt className="text-xs text-ivory-200/60">Coordinates</dt>
                <dd className="text-ivory-50">
                  {formatCoordinate(selectedPlace.latitude)}°, {formatCoordinate(selectedPlace.longitude)}°
                </dd>
              </div>
              <div>
                <dt className="text-xs text-ivory-200/60">Time zone</dt>
                <dd className="text-ivory-50">{selectedPlace.timezone}</dd>
              </div>
            </dl>
            <p className="mt-3 text-xs text-ivory-200/60">
              Place data ©{' '}
              <a
                href="https://creativecommons.org/licenses/by/4.0/"
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-8 items-center underline underline-offset-2 hover:text-ivory-100"
              >
                GeoNames
              </a>
              , CC BY 4.0. Coordinates and time zone below stay editable.
            </p>
          </section>
        )}
        <Field
          id={id('birth_date')}
          label={<>Date of birth{requiredMark}</>}
          hint="Use the calendar picker to avoid day/month mix-ups. Accepted range: 1 Jan 1800 to 31 Dec 2100."
          error={shown.birth_date}
        >
          <input
            {...aria('birth_date')}
            ref={registerRef('birth_date')}
            type="date"
            min={MIN_DATE}
            max={MAX_DATE}
            className={inputClass}
            value={values.birth_date}
            required
            onChange={(e) => update('birth_date', e.target.value)}
          />
        </Field>
        <Field
          id={id('birth_time')}
          label={<>Exact time of birth{requiredMark}</>}
          hint="24-hour clock, as recorded on the birth certificate. Midnight is 00:00:00; noon is 12:00:00."
          error={shown.birth_time}
        >
          <input
            {...aria('birth_time')}
            ref={registerRef('birth_time')}
            type="time"
            step={1}
            className={inputClass}
            value={values.birth_time}
            required
            onChange={(e) => update('birth_time', e.target.value)}
          />
        </Field>
        <div className="sm:col-span-2">
          <button
            type="button"
            aria-controls={id('latitude')}
            aria-describedby={`${uid}-manual-hint`}
            onClick={() => fieldRefs.current.latitude?.focus()}
            className="w-full rounded-full border border-gold-400/60 px-4 py-2 text-sm text-gold-200 transition hover:bg-gold-500/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/50 sm:w-auto"
          >
            Enter coordinates manually
          </button>
          <p id={`${uid}-manual-hint`} className="mt-2 text-xs text-ivory-200/50">
            Place search is optional. Enter latitude, longitude and time zone here if search is unavailable or you
            already know them. Kundli generation does not require a search result.
          </p>
        </div>
        <Field
          id={id('latitude')}
          label={<>Latitude{requiredMark}</>}
          hint="Decimal degrees. North positive, South negative (e.g. 28.6139 for New Delhi)."
          error={shown.latitude}
        >
          <input
            {...aria('latitude')}
            ref={registerRef('latitude')}
            inputMode="decimal"
            className={inputClass}
            value={values.latitude}
            placeholder="28.6139"
            required
            onChange={(e) => update('latitude', e.target.value)}
          />
        </Field>
        <Field
          id={id('longitude')}
          label={<>Longitude{requiredMark}</>}
          hint="Decimal degrees. East positive, West negative (e.g. 77.2090 for New Delhi)."
          error={shown.longitude}
        >
          <input
            {...aria('longitude')}
            ref={registerRef('longitude')}
            inputMode="decimal"
            className={inputClass}
            value={values.longitude}
            placeholder="77.2090"
            required
            onChange={(e) => update('longitude', e.target.value)}
          />
        </Field>
        <Field
          id={id('timezone')}
          label={<>Time zone (IANA){requiredMark}</>}
          hint="The time zone of the birthplace, e.g. Asia/Kolkata for India. Recorded offsets for that zone are used, but older local time standards are not always represented accurately."
          error={shown.timezone}
        >
          <input
            {...aria('timezone')}
            ref={registerRef('timezone')}
            list={`${uid}-tz-list`}
            className={inputClass}
            value={values.timezone}
            autoComplete="off"
            required
            onChange={(e) => update('timezone', e.target.value)}
          />
          <datalist id={`${uid}-tz-list`}>
            {tzOptions.map((tz) => (
              <option key={tz} value={tz} />
            ))}
          </datalist>
        </Field>
        <Field id={id('node_type')} label="Rahu / Ketu calculation" hint="Mean node is the common traditional default.">
          <select
            {...aria('node_type')}
            ref={registerRef('node_type')}
            className={inputClass}
            value={values.node_type}
            onChange={(e) => update('node_type', e.target.value as NodeType)}
          >
            <option value="mean">Mean node</option>
            <option value="true">True node</option>
          </select>
        </Field>
      </div>
      {timeNotice && (
        <p className="rounded-xl border border-gold-500/30 bg-navy-950/40 px-4 py-3 text-sm leading-relaxed text-ivory-100">
          {HISTORICAL_NOTICE_TEXT[timeNotice]}
        </p>
      )}
      <p className="text-xs text-ivory-200/50">
        <span aria-hidden="true" className="text-gold-400">
          *
        </span>{' '}
        Required field.
      </p>

      {ambiguity && (
        <div role="alert" className="rounded-xl border border-gold-500/40 bg-gold-500/10 p-4 text-sm text-ivory-100">
          <p>{ambiguity.message}</p>
          <div className="mt-3 flex flex-wrap gap-3">
            {ambiguity.options.map((option) => (
              <button
                key={option.option}
                type="button"
                disabled={submitting}
                onClick={(e) => submit(e, option.option as AmbiguityResolution)}
                className="rounded-full border border-gold-400/60 px-4 py-1.5 text-gold-200 transition hover:bg-gold-500/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/50 disabled:opacity-50"
              >
                Use {option.option} occurrence (UTC{option.utc_offset})
              </button>
            ))}
          </div>
        </div>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded-full bg-gold-500 px-8 py-3 font-medium text-navy-950 transition hover:bg-gold-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/60 focus-visible:ring-offset-2 focus-visible:ring-offset-navy-900 disabled:cursor-wait disabled:opacity-60 sm:w-auto"
      >
        {submitting ? 'Calculating…' : 'Generate Kundli'}
      </button>
    </form>
  )
}
