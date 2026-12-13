/**
 * Client-side mirrors of the API's booking rules. They exist for instant
 * feedback only: the server re-checks everything and stays the authority.
 */

function hasStarted(event, now) {
  // Matches the API: an event whose start time is now has already begun.
  return new Date(event.date_time).getTime() <= now.getTime()
}

export function bookability(event, now = new Date()) {
  if (hasStarted(event, now)) return { bookable: false, reason: 'started' }
  if (event.seats_available <= 0) return { bookable: false, reason: 'sold_out' }
  return { bookable: true, reason: null }
}

const WHOLE_NUMBER = /^-?\d+$/

/** Returns an error sentence for the ticket input, or null when it is valid. */
export function validateTicketCount(input, seatsAvailable) {
  const text = String(input).trim()
  if (text === '') return 'Enter how many tickets you want'
  // A regex, not Number(): Number accepts "1e1", "0x2" and " 3 " as integers.
  if (!WHOLE_NUMBER.test(text)) return 'Tickets must be a whole number'
  const count = Number(text)
  if (count < 1) return 'Choose at least 1 ticket'
  if (count > seatsAvailable) return `Only ${seatsAvailable} seats left`
  return null
}

export function canCancel(booking, now = new Date()) {
  return booking.status === 'confirmed' && !hasStarted(booking.event, now)
}
