import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react'

import { ApiError } from '../../services/api.ts'
import { MAX_QUERY_LENGTH, MIN_QUERY_LENGTH, searchPlaces } from '../../services/places.ts'
import type { PlaceMatch, PlaceSearchAttribution } from '../../types/places.ts'

const DEBOUNCE_MS = 300

type Status = 'idle' | 'loading' | 'success' | 'error'

export interface BirthplaceSearchProps {
  id?: string
  label?: string
  placeholder?: string
  /** Called only when the user explicitly picks a result by keyboard, mouse or touch. */
  onSelect: (place: PlaceMatch) => void
  /**
   * Called whenever the user types or otherwise edits this field's text
   * (never for the programmatic update `choose()` or `resetSignal` make).
   * Lets the parent invalidate a previously selected place immediately,
   * before the new text is ever treated as a selection.
   */
  onQueryChange?: (query: string) => void
  disabled?: boolean
  /**
   * Increment after the parent discards the selected place (for example when
   * coordinates are edited by hand) to clear this field. The initial value
   * does not clear anything.
   */
  resetSignal?: number
}

function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : 'Place search could not be reached.'
}

/** "Mumbai, Maharashtra, India" — omits a blank region (some countries have none). */
export function placeLabel(place: PlaceMatch): string {
  const parts = [place.name, place.admin1_name, place.country_name].filter((part) => part.trim())
  return parts.join(', ')
}

function optionId(uid: string, index: number): string {
  return `${uid}-option-${index}`
}

export default function BirthplaceSearch({
  id,
  label = 'Birthplace',
  placeholder = 'Start typing a city or town…',
  onSelect,
  onQueryChange,
  disabled = false,
  resetSignal,
}: BirthplaceSearchProps) {
  const uid = useId()
  const inputId = id ?? `${uid}-input`
  const listboxId = `${uid}-listbox`

  const [query, setQuery] = useState('')
  const [open, setOpen] = useState(false)
  const [status, setStatus] = useState<Status>('idle')
  const [results, setResults] = useState<PlaceMatch[]>([])
  const [error, setError] = useState<string | null>(null)
  const [attribution, setAttribution] = useState<PlaceSearchAttribution | null>(null)
  const [activeIndex, setActiveIndex] = useState(-1)

  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const controllerRef = useRef<AbortController | null>(null)
  const seenReset = useRef<number | undefined>(undefined)
  const skipQuery = useRef(false)

  useEffect(
    () => () => {
      if (timerRef.current) clearTimeout(timerRef.current)
      controllerRef.current?.abort()
    },
    [],
  )

  useEffect(() => {
    if (skipQuery.current) {
      // The query was replaced with the chosen place's label. Searching for
      // that label would reopen the list, often with no match.
      skipQuery.current = false
      if (timerRef.current) clearTimeout(timerRef.current)
      controllerRef.current?.abort()
      return
    }

    if (timerRef.current) clearTimeout(timerRef.current)
    controllerRef.current?.abort()

    const trimmed = query.trim()
    if (trimmed.length < MIN_QUERY_LENGTH) {
      setStatus('idle')
      setResults([])
      setError(null)
      setOpen(false)
      setActiveIndex(-1)
      return
    }

    timerRef.current = setTimeout(() => {
      const controller = new AbortController()
      controllerRef.current = controller
      setStatus('loading')
      setError(null)
      setOpen(true)
      searchPlaces(trimmed.slice(0, MAX_QUERY_LENGTH), undefined, controller.signal)
        .then((response) => {
          if (controller.signal.aborted) return
          setResults(response.results)
          setAttribution(response.attribution)
          setStatus('success')
          setActiveIndex(-1)
        })
        .catch((err: unknown) => {
          if (controller.signal.aborted) return
          setResults([])
          setStatus('error')
          setError(errorMessage(err))
        })
    }, DEBOUNCE_MS)

    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [query])

  useEffect(() => {
    if (resetSignal === undefined) return
    if (seenReset.current === undefined || seenReset.current === resetSignal) {
      seenReset.current = resetSignal
      return
    }
    seenReset.current = resetSignal
    if (timerRef.current) clearTimeout(timerRef.current)
    controllerRef.current?.abort()
    setQuery('')
    setOpen(false)
    setStatus('idle')
    setResults([])
    setError(null)
    setActiveIndex(-1)
  }, [resetSignal])

  function choose(place: PlaceMatch) {
    const label = placeLabel(place)
    if (label !== query) skipQuery.current = true
    onSelect(place)
    setQuery(label)
    setOpen(false)
    setActiveIndex(-1)
    setResults([])
    setStatus('idle')
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    // Enter in a text field submits the surrounding form. Choosing a place, or
    // typing in this field, must not generate a Kundli.
    if (event.key === 'Enter') {
      event.preventDefault()
      if (open && activeIndex >= 0 && activeIndex < results.length) choose(results[activeIndex])
      return
    }
    if (event.key === 'Escape') {
      if (open) {
        event.preventDefault()
        setOpen(false)
        setActiveIndex(-1)
      }
      return
    }
    if (!open || results.length === 0) return
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActiveIndex((prev) => (prev + 1) % results.length)
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveIndex((prev) => (prev <= 0 ? results.length - 1 : prev - 1))
    }
  }

  const trimmedLength = query.trim().length
  const showNoResults = status === 'success' && results.length === 0 && trimmedLength >= MIN_QUERY_LENGTH
  const showDropdown = open && (status === 'loading' || status === 'error' || results.length > 0 || showNoResults)

  return (
    <div className="relative">
      <label htmlFor={inputId} className="mb-1.5 block text-sm font-medium text-ivory-100">
        {label}
      </label>
      <input
        id={inputId}
        type="text"
        role="combobox"
        aria-expanded={showDropdown}
        aria-controls={listboxId}
        aria-autocomplete="list"
        aria-activedescendant={activeIndex >= 0 ? optionId(uid, activeIndex) : undefined}
        autoComplete="off"
        maxLength={MAX_QUERY_LENGTH}
        disabled={disabled}
        placeholder={placeholder}
        value={query}
        onChange={(event) => {
          setQuery(event.target.value)
          onQueryChange?.(event.target.value)
        }}
        onKeyDown={handleKeyDown}
        onFocus={() => {
          if (results.length > 0 || status === 'error') setOpen(true)
        }}
        className="w-full rounded-xl border border-ivory-200/15 bg-navy-950/60 px-3.5 py-2.5 text-ivory-50 placeholder:text-ivory-200/30 focus-visible:border-gold-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-400/40 disabled:cursor-not-allowed disabled:opacity-50"
      />

      {showDropdown && (
        <div className="absolute z-10 mt-1.5 w-full overflow-hidden rounded-xl border border-ivory-200/15 bg-navy-900 shadow-xl shadow-black/40">
          {status === 'loading' && (
            <p role="status" className="px-3.5 py-2.5 text-sm text-ivory-200/70">
              Searching…
            </p>
          )}

          {status === 'error' && (
            <p role="alert" className="px-3.5 py-2.5 text-sm text-rose-300">
              {error}
            </p>
          )}

          {showNoResults && (
            <p role="status" className="px-3.5 py-2.5 text-sm text-ivory-200/70">
              No places found for &ldquo;{query.trim()}&rdquo;. You can enter coordinates manually below.
            </p>
          )}

          {status === 'success' && results.length > 0 && (
            <ul
              id={listboxId}
              role="listbox"
              aria-label={`${label} results`}
              className="max-h-64 overflow-y-auto py-1"
            >
              {results.map((place, index) => {
                const historic =
                  place.matched_kind === 'alternate' && place.matched_name !== place.name
                    ? place.matched_name
                    : null
                const active = index === activeIndex
                return (
                  <li key={place.geoname_id} role="presentation">
                    <button
                      type="button"
                      id={optionId(uid, index)}
                      role="option"
                      aria-selected={active}
                      onMouseEnter={() => setActiveIndex(index)}
                      // onMouseDown fires before the input's blur, so the click is not
                      // lost when the input loses focus; works for touch too.
                      onMouseDown={(event) => event.preventDefault()}
                      onClick={() => choose(place)}
                      className={`block w-full px-3.5 py-2.5 text-left transition ${
                        active ? 'bg-gold-500/15 text-gold-100' : 'text-ivory-100 hover:bg-gold-500/10'
                      }`}
                    >
                      <div className="text-sm font-medium">{placeLabel(place)}</div>
                      <div className="mt-0.5 text-xs text-ivory-200/60">
                        {place.timezone}
                        {historic && <span> · matched historical name &ldquo;{historic}&rdquo;</span>}
                      </div>
                    </button>
                  </li>
                )
              })}
            </ul>
          )}

          {status === 'success' && results.length > 0 && attribution && (
            <p className="border-t border-ivory-200/10 px-3.5 py-2 text-xs text-ivory-200/40">
              Place data ©{' '}
              <a
                href={attribution.license_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-8 items-center underline-offset-2 hover:underline"
              >
                {attribution.name}
              </a>
              , {attribution.license}
            </p>
          )}
        </div>
      )}
    </div>
  )
}
