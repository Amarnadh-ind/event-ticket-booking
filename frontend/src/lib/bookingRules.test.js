import { describe, expect, it } from 'vitest'

import { bookability, canCancel, validateTicketCount } from './bookingRules'

const NOW = new Date('2027-01-10T12:00:00Z')

function event(overrides = {}) {
  return { id: 1, date_time: '2027-01-20T14:00:00Z', seats_available: 40, ...overrides }
}

describe('bookability', () => {
  it('is bookable when the event is in the future and has seats', () => {
    expect(bookability(event(), NOW)).toEqual({ bookable: true, reason: null })
  })

  it('is not bookable once sold out', () => {
    expect(bookability(event({ seats_available: 0 }), NOW)).toEqual({ bookable: false, reason: 'sold_out' })
  })

  it('is not bookable once the event has started', () => {
    const started = event({ date_time: '2027-01-10T11:59:00Z' })

    expect(bookability(started, NOW)).toEqual({ bookable: false, reason: 'started' })
  })

  it('treats an event starting exactly now as started, like the API does', () => {
    expect(bookability(event({ date_time: NOW.toISOString() }), NOW).reason).toBe('started')
  })

  it('reports "started" ahead of "sold out" when both apply', () => {
    const both = event({ date_time: '2027-01-01T00:00:00Z', seats_available: 0 })

    expect(bookability(both, NOW).reason).toBe('started')
  })
})

describe('validateTicketCount', () => {
  it('accepts a whole number between 1 and the seats left', () => {
    expect(validateTicketCount('1', 40)).toBeNull()
    expect(validateTicketCount('10', 40)).toBeNull()
  })

  it.each([
    ['', 'Enter how many tickets you want'],
    ['0', 'Choose at least 1 ticket'],
    ['-2', 'Choose at least 1 ticket'],
    ['1.5', 'Tickets must be a whole number'],
    ['abc', 'Tickets must be a whole number'],
    ['1e1', 'Tickets must be a whole number'],
  ])('rejects %j with "%s"', (input, message) => {
    expect(validateTicketCount(input, 40)).toBe(message)
  })

  it('rejects more tickets than seats left, naming the limit', () => {
    expect(validateTicketCount('5', 3)).toBe('Only 3 seats left')
  })
})

describe('canCancel', () => {
  function booking(overrides = {}) {
    return { id: 9, status: 'confirmed', event: event(), ...overrides }
  }

  it('allows cancelling a confirmed booking before the event starts', () => {
    expect(canCancel(booking(), NOW)).toBe(true)
  })

  it('does not allow cancelling an already cancelled booking', () => {
    expect(canCancel(booking({ status: 'cancelled' }), NOW)).toBe(false)
  })

  it('does not allow cancelling once the event has started', () => {
    const past = booking({ event: event({ date_time: '2027-01-09T10:00:00Z' }) })

    expect(canCancel(past, NOW)).toBe(false)
  })
})
