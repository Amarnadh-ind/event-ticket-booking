import { describe, expect, it } from 'vitest'

import { emptyEventForm, eventToForm, formToPayload, validateEventForm } from './eventForm'

// datetime-local inputs hold wall-clock time in the browser's zone; tests pin
// the conversion by comparing against the same local Date the browser builds.
const LOCAL = '2027-03-15T19:30'

function form(overrides = {}) {
  return {
    event_code: 'rock-2027',
    name: ' Rock Night ',
    venue: 'Arena',
    category: 'concert',
    date_time: LOCAL,
    price: '1500.50',
    seats_available: '200',
    ...overrides,
  }
}

describe('formToPayload', () => {
  it('converts local date-time to UTC ISO and numbers to numbers', () => {
    const payload = formToPayload(form())

    expect(payload).toEqual({
      event_code: 'rock-2027',
      name: 'Rock Night',
      venue: 'Arena',
      category: 'concert',
      date_time: new Date(LOCAL).toISOString(),
      price: 1500.5,
      seats_available: 200,
    })
  })

  it('leaves seats out when editing, because seats only change via add-seats', () => {
    expect(formToPayload(form(), { editing: true })).not.toHaveProperty('seats_available')
  })
})

describe('eventToForm', () => {
  it('round-trips an API event into editable local values', () => {
    const iso = new Date(LOCAL).toISOString()

    const values = eventToForm({
      event_code: 'ROCK-2027', name: 'Rock Night', venue: 'Arena', category: 'concert',
      date_time: iso, price: 1500.5, seats_available: 200,
    })

    expect(values).toEqual({
      event_code: 'ROCK-2027', name: 'Rock Night', venue: 'Arena', category: 'concert',
      date_time: LOCAL, price: '1500.5', seats_available: '200',
    })
  })
})

describe('validateEventForm', () => {
  const NOW = new Date('2027-01-01T00:00:00Z')

  it('returns no errors for a valid form', () => {
    expect(validateEventForm(form(), NOW)).toEqual({})
  })

  it('reports each problem against its field', () => {
    const errors = validateEventForm(
      { ...emptyEventForm(), event_code: 'x!', price: '-1', seats_available: '2.5' },
      NOW,
    )

    expect(errors).toEqual({
      event_code: 'Use 3-20 letters, digits or hyphens',
      name: 'Name is required',
      venue: 'Venue is required',
      date_time: 'Pick a date and time',
      price: 'Price must be 0 or more',
      seats_available: 'Seats must be a whole number, 0 or more',
    })
  })

  it('rejects a date in the past', () => {
    expect(validateEventForm(form({ date_time: '2020-01-01T10:00' }), NOW)).toEqual({
      date_time: 'Pick a time in the future',
    })
  })

  it('does not validate seats when editing', () => {
    expect(validateEventForm(form({ seats_available: '' }), NOW, { editing: true })).toEqual({})
  })
})
