// en-IN gives Indian digit grouping (₹1,00,000) to match the rupee prices.
const rupees = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
})

export function formatPrice(amount) {
  const value = Number(amount)
  // Show paise only when there are any: "₹1,500" but "₹1,500.50".
  return Number.isInteger(value) ? rupees.format(value) : rupees.format(value).replace(/\.(\d)$/, '.$10')
}

// Times come from the API in UTC; people read them in their own time zone.
const dateLabel = new Intl.DateTimeFormat('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })
const timeLabel = new Intl.DateTimeFormat('en-IN', { hour: 'numeric', minute: '2-digit' })
const fullLabel = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' })

export function formatEventDate(iso) {
  const date = new Date(iso)
  return `${dateLabel.format(date)} · ${timeLabel.format(date)}`
}

export function formatDateTime(iso) {
  return fullLabel.format(new Date(iso))
}

export function dateParts(iso) {
  const date = new Date(iso)
  return {
    day: date.getDate(),
    month: date.toLocaleString('en-IN', { month: 'short' }),
  }
}

export function seatsLabel(count) {
  return `${count} ${count === 1 ? 'seat' : 'seats'} left`
}

export const CATEGORY_LABELS = {
  concert: 'Concert',
  conference: 'Conference',
  sports: 'Sports',
  theatre: 'Theatre',
  other: 'Other',
}
