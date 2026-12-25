import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { PlaceMatch } from '../../types/places.ts'
import BirthDetailsForm, {
  historicalTimeNotice,
  toKundliRequest,
  validateBirthForm,
  type AmbiguityPrompt,
  type BirthFormValues,
} from './BirthDetailsForm.tsx'

const valid: BirthFormValues = {
  name: 'Asha',
  place_name: '',
  birth_date: '1990-05-10',
  birth_time: '10:30',
  latitude: '19.076',
  longitude: '72.8777',
  timezone: 'Asia/Kolkata',
  node_type: 'mean',
}

describe('validateBirthForm', () => {
  it('accepts valid values', () => {
    expect(validateBirthForm(valid)).toEqual({})
  })

  it.each([
    [{ name: ' ' }, 'name'],
    [{ birth_date: '' }, 'birth_date'],
    [{ birth_date: '1700-01-01' }, 'birth_date'],
    [{ birth_time: '' }, 'birth_time'],
    [{ latitude: 'abc' }, 'latitude'],
    [{ latitude: '95' }, 'latitude'],
    [{ longitude: '200' }, 'longitude'],
    [{ longitude: '12,5' }, 'longitude'],
    [{ timezone: '' }, 'timezone'],
  ])('rejects %o', (override, field) => {
    expect(validateBirthForm({ ...valid, ...override })).toHaveProperty(field)
  })
})

describe('toKundliRequest', () => {
  it('converts strings to the API payload', () => {
    expect(toKundliRequest({ ...valid, place_name: ' Mumbai ' }, 'later')).toEqual({
      name: 'Asha',
      birth_date: '1990-05-10',
      birth_time: '10:30',
      latitude: 19.076,
      longitude: 72.8777,
      timezone: 'Asia/Kolkata',
      place_name: 'Mumbai',
      ambiguous_time_resolution: 'later',
      settings: { node_type: 'mean' },
    })
  })
})

describe('BirthDetailsForm', () => {
  it('shows field errors and does not submit when empty', () => {
    const onSubmit = vi.fn()
    render(<BirthDetailsForm onSubmit={onSubmit} submitting={false} serverFieldErrors={{}} ambiguity={null} />)

    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    expect(onSubmit).not.toHaveBeenCalled()
    expect(screen.getByText('Please enter a name.')).toBeInTheDocument()
    expect(screen.getByLabelText(/^Latitude/)).toHaveAttribute('aria-invalid', 'true')
  })

  it('displays server-side field errors', () => {
    render(
      <BirthDetailsForm
        onSubmit={vi.fn()}
        submitting={false}
        serverFieldErrors={{ timezone: 'Unknown time zone' }}
        ambiguity={null}
      />,
    )
    expect(screen.getByText('Unknown time zone')).toBeInTheDocument()
  })

  it('moves keyboard focus to the first invalid field on submit', () => {
    render(<BirthDetailsForm onSubmit={vi.fn()} submitting={false} serverFieldErrors={{}} ambiguity={null} />)

    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    // "Name" is first in form order, so it should receive focus, not a later field.
    expect(screen.getByLabelText(/^Name/)).toHaveFocus()
  })

  it('marks required fields with a visible, screen-reader-hidden indicator', () => {
    render(<BirthDetailsForm onSubmit={vi.fn()} submitting={false} serverFieldErrors={{}} ambiguity={null} />)

    const latitude = screen.getByLabelText(/^Latitude/)
    const latitudeLabel = document.querySelector(`label[for="${latitude.id}"]`)
    expect(latitudeLabel?.querySelector('[aria-hidden="true"]')).toHaveTextContent('*')
    expect(latitude).toBeRequired()
  })

  it('clarifies midnight vs noon in the birth-time hint', () => {
    render(<BirthDetailsForm onSubmit={vi.fn()} submitting={false} serverFieldErrors={{}} ambiguity={null} />)
    expect(screen.getByText(/midnight is 00:00:00; noon is 12:00:00/i)).toBeInTheDocument()
  })
})

const MYSURU: PlaceMatch = {
  geoname_id: 1262321,
  name: 'Mysuru',
  matched_name: 'Mysuru',
  matched_kind: 'primary',
  match: 'exact',
  country_code: 'IN',
  country_name: 'India',
  admin1_code: '19',
  admin1_name: 'Karnataka',
  latitude: 12.29791,
  longitude: 76.63925,
  timezone: 'Asia/Kolkata',
  population: 920550,
}

const HYDERABAD_IN: PlaceMatch = {
  geoname_id: 1269843,
  name: 'Hyderabad',
  matched_name: 'Hyderabad',
  matched_kind: 'primary',
  match: 'exact',
  country_code: 'IN',
  country_name: 'India',
  admin1_code: '19',
  admin1_name: 'Telangana',
  latitude: 17.38405,
  longitude: 78.45636,
  timezone: 'Asia/Kolkata',
  population: 6809970,
}

const HYDERABAD_PK: PlaceMatch = {
  geoname_id: 1176734,
  name: 'Hyderabad',
  matched_name: 'Hyderabad',
  matched_kind: 'primary',
  match: 'exact',
  country_code: 'PK',
  country_name: 'Pakistan',
  admin1_code: '05',
  admin1_name: 'Sindh',
  latitude: 25.39689,
  longitude: 68.37718,
  timezone: 'Asia/Karachi',
  population: 1921275,
}

const ATTRIBUTION = {
  name: 'GeoNames',
  license: 'CC BY 4.0',
  license_url: 'https://creativecommons.org/licenses/by/4.0/',
}

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

function renderForm(onSubmit = vi.fn(), ambiguity: AmbiguityPrompt | null = null) {
  render(
    <BirthDetailsForm onSubmit={onSubmit} submitting={false} serverFieldErrors={{}} ambiguity={ambiguity} />,
  )
  return onSubmit
}

function setField(label: RegExp, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
}

function fillIdentity(date = '1990-05-10') {
  setField(/^name/i, 'Asha')
  setField(/date of birth/i, date)
  setField(/time of birth/i, '10:30')
}

function fillManualCoordinates() {
  setField(/^latitude/i, '19.076')
  setField(/^longitude/i, '72.8777')
  setField(/time zone/i, 'Asia/Kolkata')
}

async function choosePlace(query: string, results: PlaceMatch[], optionName: RegExp) {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    json({ query, limit: 8, results, attribution: ATTRIBUTION }),
  )
  fireEvent.change(screen.getByRole('combobox', { name: /search for a birthplace/i }), {
    target: { value: query },
  })
  await act(async () => {
    await vi.advanceTimersByTimeAsync(300)
  })
  fireEvent.click(screen.getByRole('option', { name: optionName }))
}

describe('historicalTimeNotice', () => {
  it('warns about Indian local time before 1955 and general history before 1970', () => {
    expect(historicalTimeNotice('1954-12-31', 'Asia/Kolkata', null)).toBe('indian_before_1955')
    expect(historicalTimeNotice('1947-08-15', 'Asia/Karachi', 'IN')).toBe('indian_before_1955')
    expect(historicalTimeNotice('1955-01-01', 'Asia/Kolkata', 'IN')).toBe('before_1970')
    expect(historicalTimeNotice('1960-01-01', 'Asia/Karachi', 'PK')).toBe('before_1970')
    expect(historicalTimeNotice('1970-01-01', 'Asia/Kolkata', 'IN')).toBeNull()
    expect(historicalTimeNotice('', 'Asia/Kolkata', 'IN')).toBeNull()
  })
})

describe('BirthDetailsForm place search', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('fills coordinates, time zone and the confirmation summary from Mysuru', async () => {
    renderForm()
    await choosePlace('Mysuru', [MYSURU], /Mysuru, Karnataka, India/)

    expect(screen.getByLabelText(/^latitude/i)).toHaveValue('12.29791')
    expect(screen.getByLabelText(/^longitude/i)).toHaveValue('76.63925')
    expect(screen.getByLabelText(/time zone/i)).toHaveValue('Asia/Kolkata')
    expect(screen.queryByLabelText(/birthplace \(optional/i)).not.toBeInTheDocument()

    const summary = screen.getByRole('region', { name: 'Selected birthplace' })
    expect(summary).toHaveTextContent('Mysuru')
    expect(summary).toHaveTextContent('Karnataka')
    expect(summary).toHaveTextContent('India')
    expect(summary).toHaveTextContent('12.29791°')
    expect(summary).toHaveTextContent('76.63925°')
    expect(summary).toHaveTextContent('Asia/Kolkata')
    expect(within(summary).getByRole('link', { name: 'GeoNames' }).className).toMatch(/\bmin-h-8\b/)
  })

  it('fills Asia/Karachi when Hyderabad, Pakistan is selected', async () => {
    renderForm()
    await choosePlace('Hyderabad', [HYDERABAD_PK], /Hyderabad, Sindh, Pakistan/)

    expect(screen.getByLabelText(/time zone/i)).toHaveValue('Asia/Karachi')
    expect(screen.getByLabelText(/^latitude/i)).toHaveValue('25.39689')
    expect(screen.getByLabelText(/^longitude/i)).toHaveValue('68.37718')
    expect(screen.getByRole('region', { name: 'Selected birthplace' })).toHaveTextContent('Pakistan')
  })

  it('clears the selected place when coordinates are edited and keeps the typed values', async () => {
    const onSubmit = renderForm()
    fillIdentity()
    await choosePlace('Mysuru', [MYSURU], /Mysuru, Karnataka, India/)

    setField(/^latitude/i, '12.30')

    expect(screen.queryByRole('region', { name: 'Selected birthplace' })).not.toBeInTheDocument()
    expect(screen.getByLabelText(/^latitude/i)).toHaveValue('12.30')
    expect(screen.getByLabelText(/^longitude/i)).toHaveValue('76.63925')
    expect(screen.getByLabelText(/time zone/i)).toHaveValue('Asia/Kolkata')
    expect(screen.getByRole('combobox', { name: /search for a birthplace/i })).toHaveValue('')

    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))
    expect(onSubmit.mock.calls[0][0]).toMatchObject({ latitude: 12.3, longitude: 76.63925 })
    expect(onSubmit.mock.calls[0][0]).not.toHaveProperty('place_name')
  })

  it('invalidates the Mysuru selection the instant the query is edited, before any new place is chosen', async () => {
    const onSubmit = renderForm()
    fillIdentity()
    await choosePlace('Mysuru', [MYSURU], /Mysuru, Karnataka, India/)
    expect(screen.getByRole('region', { name: 'Selected birthplace' })).toBeInTheDocument()

    // Typing over the selected label, without choosing a result, must drop
    // Mysuru's coordinates and time zone immediately -- not just once (or if
    // ever) a new place happens to be chosen.
    fireEvent.change(screen.getByRole('combobox', { name: /search for a birthplace/i }), {
      target: { value: 'Bengaluru' },
    })

    expect(screen.queryByRole('region', { name: 'Selected birthplace' })).not.toBeInTheDocument()
    expect(screen.getByLabelText(/^latitude/i)).toHaveValue('')
    expect(screen.getByLabelText(/^longitude/i)).toHaveValue('')
    expect(screen.getByLabelText(/time zone/i)).toHaveValue('')
    // The user's typed text is left alone; only the form's place association is cleared.
    expect(screen.getByRole('combobox', { name: /search for a birthplace/i })).toHaveValue('Bengaluru')

    // Submitting now (still no place chosen) must fail validation rather than
    // silently send Mysuru's coordinates under a blank or mismatched name.
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))
    expect(onSubmit).not.toHaveBeenCalled()
    expect(screen.getByLabelText(/^latitude/i)).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByLabelText(/time zone/i)).toHaveAttribute('aria-invalid', 'true')
  })

  it('replaces one selected Hyderabad with the other without mixing their coordinates or time zones', async () => {
    const onSubmit = renderForm()
    fillIdentity()
    await choosePlace('Hyderabad', [HYDERABAD_IN], /Hyderabad, Telangana, India/)
    expect(screen.getByLabelText(/time zone/i)).toHaveValue('Asia/Kolkata')
    expect(screen.getByLabelText(/^latitude/i)).toHaveValue('17.38405')

    // Editing the query to search again drops the first Hyderabad immediately,
    // before the second one is ever chosen.
    await choosePlace('Hyderabad', [HYDERABAD_PK], /Hyderabad, Sindh, Pakistan/)

    expect(screen.getByLabelText(/time zone/i)).toHaveValue('Asia/Karachi')
    expect(screen.getByLabelText(/^latitude/i)).toHaveValue('25.39689')
    expect(screen.getByLabelText(/^longitude/i)).toHaveValue('68.37718')
    const summary = screen.getByRole('region', { name: 'Selected birthplace' })
    expect(summary).toHaveTextContent('Pakistan')
    expect(summary).not.toHaveTextContent('Telangana')

    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))
    expect(onSubmit).toHaveBeenCalledTimes(1)
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      latitude: 25.39689,
      longitude: 68.37718,
      timezone: 'Asia/Karachi',
    })
  })

  it('clears a previously selected birthplace when the search box is emptied', async () => {
    renderForm()
    await choosePlace('Mysuru', [MYSURU], /Mysuru, Karnataka, India/)

    fireEvent.change(screen.getByRole('combobox', { name: /search for a birthplace/i }), {
      target: { value: '' },
    })

    expect(screen.queryByRole('region', { name: 'Selected birthplace' })).not.toBeInTheDocument()
    expect(screen.getByLabelText(/^latitude/i)).toHaveValue('')
    expect(screen.getByLabelText(/^longitude/i)).toHaveValue('')
    expect(screen.getByLabelText(/time zone/i)).toHaveValue('')
  })

  it('accepts a full manual re-entry after a selection is invalidated by editing the query', async () => {
    const onSubmit = renderForm()
    fillIdentity()
    await choosePlace('Mysuru', [MYSURU], /Mysuru, Karnataka, India/)

    fireEvent.change(screen.getByRole('combobox', { name: /search for a birthplace/i }), {
      target: { value: 'Somewhere else' },
    })
    fillManualCoordinates()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    expect(onSubmit).toHaveBeenCalledTimes(1)
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      latitude: 19.076,
      longitude: 72.8777,
      timezone: 'Asia/Kolkata',
    })
    expect(onSubmit.mock.calls[0][0]).not.toHaveProperty('place_name')
  })

  it('does not submit the form merely from editing the search query after a selection', async () => {
    const onSubmit = renderForm()
    fillIdentity()
    await choosePlace('Mysuru', [MYSURU], /Mysuru, Karnataka, India/)

    fireEvent.change(screen.getByRole('combobox', { name: /search for a birthplace/i }), {
      target: { value: 'Bengaluru' },
    })
    fireEvent.keyDown(screen.getByRole('combobox', { name: /search for a birthplace/i }), { key: 'Enter' })

    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('submits manual coordinates when search is never used', () => {
    const onSubmit = renderForm()
    fillIdentity()
    fireEvent.click(screen.getByRole('button', { name: /enter coordinates manually/i }))
    fillManualCoordinates()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    expect(onSubmit).toHaveBeenCalledTimes(1)
    expect(onSubmit).toHaveBeenCalledWith({
      name: 'Asha',
      birth_date: '1990-05-10',
      birth_time: '10:30',
      latitude: 19.076,
      longitude: 72.8777,
      timezone: 'Asia/Kolkata',
      settings: { node_type: 'mean' },
    })
    expect(onSubmit.mock.calls[0][0]).not.toHaveProperty('geoname_id')
  })

  it('still submits manual coordinates when place search is unavailable', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      json(
        {
          error: {
            code: 'places_unavailable',
            message: 'Place search is not available right now. Enter latitude, longitude and time zone manually.',
          },
        },
        503,
      ),
    )
    const onSubmit = renderForm()

    fireEvent.change(screen.getByRole('combobox', { name: /search for a birthplace/i }), {
      target: { value: 'Mysuru' },
    })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(300)
    })

    expect(screen.getByRole('alert')).toHaveTextContent(/enter latitude, longitude and time zone manually/i)
    expect(screen.getByRole('button', { name: /generate kundli/i })).toBeEnabled()

    fillIdentity()
    fillManualCoordinates()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    expect(onSubmit).toHaveBeenCalledTimes(1)
    expect(onSubmit.mock.calls[0][0]).toMatchObject({ latitude: 19.076, timezone: 'Asia/Kolkata' })
  })

  it('keeps rejecting an empty form and does not submit', () => {
    const onSubmit = renderForm()
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))
    expect(onSubmit).not.toHaveBeenCalled()
    expect(screen.getByText('Please enter a name.')).toBeInTheDocument()
  })

  it('still asks the user to resolve an ambiguous local time', () => {
    const onSubmit = renderForm(vi.fn(), {
      message: 'This time occurred twice.',
      options: [
        { field: 'ambiguous_time_resolution', option: 'earlier', utc_offset: '-04:00', message: '' },
        { field: 'ambiguous_time_resolution', option: 'later', utc_offset: '-05:00', message: '' },
      ],
    })
    fillIdentity()
    fillManualCoordinates()
    fireEvent.click(screen.getByRole('button', { name: /use later occurrence/i }))

    expect(onSubmit).toHaveBeenCalledTimes(1)
    expect(onSubmit.mock.calls[0][0]).toMatchObject({ ambiguous_time_resolution: 'later', timezone: 'Asia/Kolkata' })
  })

  it('shows historical time notices without blocking submission', async () => {
    const onSubmit = renderForm()

    setField(/date of birth/i, '1990-05-10')
    expect(screen.queryByText(/before 1970/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/before 1955/i)).not.toBeInTheDocument()

    setField(/date of birth/i, '1960-06-01')
    expect(screen.getByText(/before 1970/i)).toBeInTheDocument()
    expect(screen.queryByText(/before 1955/i)).not.toBeInTheDocument()

    setField(/date of birth/i, '1947-08-15')
    expect(screen.getByText(/before 1955/i)).toBeInTheDocument()
    expect(screen.getByText(/Bombay Time/i)).toBeInTheDocument()
    expect(screen.getByText(/older local time standards are not always represented accurately/i)).toBeInTheDocument()
    expect(screen.queryByText(/before 1970/i)).not.toBeInTheDocument()

    await choosePlace('Hyderabad', [HYDERABAD_PK], /Hyderabad, Sindh, Pakistan/)
    expect(screen.queryByText(/before 1955/i)).not.toBeInTheDocument()
    expect(screen.getByText(/before 1970/i)).toBeInTheDocument()

    setField(/^name/i, 'Asha')
    setField(/time of birth/i, '10:30')
    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))

    expect(onSubmit).toHaveBeenCalledTimes(1)
    expect(screen.getByText(/before 1970/i)).toBeInTheDocument()
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      birth_date: '1947-08-15',
      timezone: 'Asia/Karachi',
      latitude: 25.39689,
    })
  })

  it('submits the selected place values and does not submit while choosing', async () => {
    const onSubmit = renderForm()
    fillIdentity()
    fillManualCoordinates()

    await choosePlace('Mysuru', [MYSURU], /Mysuru, Karnataka, India/)
    expect(onSubmit).not.toHaveBeenCalled()

    const search = screen.getByRole('combobox', { name: /search for a birthplace/i })
    fireEvent.keyDown(search, { key: 'Enter' })
    expect(onSubmit).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: /generate kundli/i }))
    expect(onSubmit).toHaveBeenCalledTimes(1)
    expect(onSubmit.mock.calls[0][0]).toEqual({
      name: 'Asha',
      birth_date: '1990-05-10',
      birth_time: '10:30',
      latitude: 12.29791,
      longitude: 76.63925,
      timezone: 'Asia/Kolkata',
      place_name: 'Mysuru, Karnataka, India',
      settings: { node_type: 'mean' },
    })
    expect(onSubmit.mock.calls[0][0]).not.toHaveProperty('geoname_id')
  })

  it('moves focus to latitude from the manual-entry control', () => {
    renderForm()
    fireEvent.click(screen.getByRole('button', { name: /enter coordinates manually/i }))
    expect(screen.getByLabelText(/^latitude/i)).toHaveFocus()
  })
})
