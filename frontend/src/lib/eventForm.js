const EVENT_CODE = /^[A-Za-z0-9-]{3,20}$/
const WHOLE_NUMBER = /^\d+$/

export function emptyEventForm() {
  return {
    event_code: '',
    name: '',
    venue: '',
    category: 'concert',
    date_time: '',
    price: '',
    seats_available: '',
  }
}

// <input type="datetime-local"> speaks "YYYY-MM-DDTHH:mm" in the browser's
// own zone; the API speaks UTC. These two helpers are the only crossing point.
function localInputToIso(value) {
  return new Date(value).toISOString()
}

function isoToLocalInput(iso) {
  const date = new Date(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}`
  )
}

export function formToPayload(form, { editing = false } = {}) {
  const payload = {
    event_code: form.event_code.trim(),
    name: form.name.trim(),
    venue: form.venue.trim(),
    category: form.category,
    date_time: localInputToIso(form.date_time),
    price: Number(form.price),
  }
  if (!editing) payload.seats_available = Number(form.seats_available)
  return payload
}

export function eventToForm(event) {
  return {
    event_code: event.event_code,
    name: event.name,
    venue: event.venue,
    category: event.category,
    date_time: isoToLocalInput(event.date_time),
    price: String(event.price),
    seats_available: String(event.seats_available),
  }
}

/** Field → message map; empty when the form can be submitted. */
export function validateEventForm(form, now = new Date(), { editing = false } = {}) {
  const errors = {}
  if (!EVENT_CODE.test(form.event_code.trim())) errors.event_code = 'Use 3-20 letters, digits or hyphens'
  if (!form.name.trim()) errors.name = 'Name is required'
  if (!form.venue.trim()) errors.venue = 'Venue is required'

  if (!form.date_time) errors.date_time = 'Pick a date and time'
  else if (new Date(form.date_time).getTime() <= now.getTime()) errors.date_time = 'Pick a time in the future'

  const price = Number(form.price)
  if (form.price === '' || Number.isNaN(price) || price < 0) errors.price = 'Price must be 0 or more'

  if (!editing && !WHOLE_NUMBER.test(String(form.seats_available).trim())) {
    errors.seats_available = 'Seats must be a whole number, 0 or more'
  }
  return errors
}
