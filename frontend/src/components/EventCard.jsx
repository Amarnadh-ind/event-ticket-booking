import { bookability } from '../lib/bookingRules'
import { CATEGORY_LABELS, dateParts, formatEventDate, formatPrice, seatsLabel } from '../lib/format'

// Quiet tints instead of loud gradients: the category reads at a glance
// without competing with the single blue accent on the Book button.
const COVER_TINTS = {
  concert: 'bg-rose-50 text-rose-900',
  conference: 'bg-sky-50 text-sky-900',
  sports: 'bg-emerald-50 text-emerald-900',
  theatre: 'bg-violet-50 text-violet-900',
  other: 'bg-canvas text-ink',
}

const UNAVAILABLE_LABEL = { sold_out: 'Sold out', started: 'Started' }

export default function EventCard({ event, now = new Date(), onBook }) {
  const { bookable, reason } = bookability(event, now)
  const { day, month } = dateParts(event.date_time)
  const tint = COVER_TINTS[event.category] ?? COVER_TINTS.other

  return (
    <article className="group flex h-full flex-col overflow-hidden rounded-2xl border border-hairline bg-white transition duration-250 ease-smooth hover:-translate-y-1 hover:shadow-[0_16px_32px_rgba(0,0,0,0.08)]">
      <div className={`relative flex h-36 items-end justify-between p-5 ${tint}`}>
        <div className="leading-none">
          <div className="text-5xl font-semibold tracking-tight">{day}</div>
          <div className="mt-1 text-sm font-medium uppercase tracking-widest opacity-70">{month}</div>
        </div>
        <span className="rounded-full bg-white/70 px-3 py-1 text-xs font-medium backdrop-blur">
          {CATEGORY_LABELS[event.category] ?? event.category}
        </span>
      </div>

      <div className="flex flex-1 flex-col gap-2 p-5">
        <h3 className="text-[17px] font-semibold tracking-tight">{event.name}</h3>
        <p className="text-sm text-muted">
          {event.venue} · {formatEventDate(event.date_time)}
        </p>

        <div className="mt-auto flex items-center justify-between pt-3">
          <div>
            <div className="text-base font-semibold">{formatPrice(event.price)}</div>
            <div className={`text-xs ${bookable ? 'text-muted' : 'font-medium text-red-700'}`}>
              {bookable ? seatsLabel(event.seats_available) : UNAVAILABLE_LABEL[reason]}
            </div>
          </div>

          {bookable ? (
            <button
              type="button"
              onClick={() => onBook(event)}
              className="rounded-full bg-accent px-5 py-2 text-sm font-semibold text-white transition duration-200 ease-smooth hover:bg-accent-hover active:scale-95"
            >
              Book
            </button>
          ) : (
            <button
              type="button"
              disabled
              className="cursor-not-allowed rounded-full bg-canvas px-5 py-2 text-sm font-semibold text-muted"
            >
              {UNAVAILABLE_LABEL[reason]}
            </button>
          )}
        </div>
      </div>
    </article>
  )
}
