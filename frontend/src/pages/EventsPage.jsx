import { AnimatePresence, motion } from 'framer-motion'
import { useCallback, useEffect, useState } from 'react'

import { useAuth } from '../auth/AuthContext'
import BookingDialog from '../components/BookingDialog'
import EventCard from '../components/EventCard'
import { useToast } from '../components/Toast'
import { Button, Chip, EmptyState, ErrorBanner, Field, inputClass, Spinner } from '../components/ui'
import { CATEGORY_LABELS } from '../lib/format'
import { hasActiveFilters, toSearchParams } from '../lib/search'

const EMPTY_FILTERS = { name: '', venue: '', category: 'all', startDate: '', endDate: '', minPrice: '', maxPrice: '' }
const SEARCH_DEBOUNCE_MS = 300

function useDebounced(value, delay) {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(timer)
  }, [value, delay])
  return debounced
}

export default function EventsPage() {
  const { api } = useAuth()
  const toast = useToast()
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [showFilters, setShowFilters] = useState(false)
  const [state, setState] = useState({ events: [], loading: true, error: null })
  const [booking, setBooking] = useState(null)
  // Typing shouldn't fire a request per keystroke; every other filter is a
  // deliberate click, but debouncing the whole object keeps one code path.
  const query = useDebounced(filters, SEARCH_DEBOUNCE_MS)

  const load = useCallback(async () => {
    setState((current) => ({ ...current, loading: true, error: null }))
    try {
      const events = hasActiveFilters(query)
        ? await api.get('/api/events/search', { params: toSearchParams(query) })
        : await api.get('/api/events')
      setState({ events, loading: false, error: null })
    } catch (error) {
      setState({ events: [], loading: false, error: error.message })
    }
  }, [api, query])

  useEffect(() => {
    load()
  }, [load])

  const set = (key) => (e) => setFilters((current) => ({ ...current, [key]: e.target.value }))

  async function confirmBooking(tickets) {
    const created = await api.post(`/api/events/${booking.id}/book`, { tickets })
    setBooking(null)
    toast(`Booked ${created.tickets} ${created.tickets === 1 ? 'ticket' : 'tickets'} for ${created.event.name}`)
    load()
  }

  return (
    <>
      <section className="pt-14 pb-8 sm:pt-20">
        <h1 className="text-[40px] leading-[1.05] font-bold tracking-tight text-balance sm:text-[56px]">
          Find your next <span className="font-serif font-normal italic">experience.</span>
        </h1>
        <p className="mt-3 max-w-lg text-[17px] text-muted sm:text-[19px]">
          Concerts, conferences, sport and theatre, booked in a few taps.
        </p>

        <div className="mt-8 flex flex-col gap-4 sm:flex-row sm:items-center">
          <label className="relative flex-1 sm:max-w-sm">
            <span className="sr-only">Search events by name</span>
            <svg className="pointer-events-none absolute top-1/2 left-4 -translate-y-1/2 text-muted" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <circle cx="11" cy="11" r="7" />
              <path d="M21 21l-4.35-4.35" />
            </svg>
            <input
              type="search"
              value={filters.name}
              onChange={set('name')}
              placeholder="Search events"
              className="h-11 w-full rounded-full border border-transparent bg-canvas pr-4 pl-11 text-[15px] outline-none transition focus:border-accent focus:bg-white focus:ring-4 focus:ring-accent/15"
            />
          </label>
          <Button variant="secondary" onClick={() => setShowFilters((open) => !open)} aria-expanded={showFilters} className="self-start">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M4 6h16M7 12h10M10 18h4" />
            </svg>
            Filters
          </Button>
          {hasActiveFilters(filters) ? (
            <button type="button" onClick={() => setFilters(EMPTY_FILTERS)} className="self-start text-sm font-medium text-accent hover:underline sm:self-center">
              Clear all
            </button>
          ) : null}
        </div>

        <div className="mt-5 flex flex-wrap gap-2.5" role="group" aria-label="Category">
          {['all', ...Object.keys(CATEGORY_LABELS)].map((category) => (
            <Chip
              key={category}
              active={filters.category === category}
              onClick={() => setFilters((current) => ({ ...current, category }))}
            >
              {category === 'all' ? 'All' : CATEGORY_LABELS[category]}
            </Chip>
          ))}
        </div>

        <AnimatePresence initial={false}>
          {showFilters ? (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.25, ease: [0.25, 0.1, 0.25, 1] }}
              className="overflow-hidden"
            >
              <div className="mt-5 grid gap-4 rounded-3xl border border-hairline p-5 sm:grid-cols-2 lg:grid-cols-5">
                <Field label="Venue">{(p) => <input {...p} className={inputClass} value={filters.venue} onChange={set('venue')} placeholder="Any venue" />}</Field>
                <Field label="From">{(p) => <input {...p} type="date" className={inputClass} value={filters.startDate} onChange={set('startDate')} />}</Field>
                <Field label="To">{(p) => <input {...p} type="date" className={inputClass} value={filters.endDate} min={filters.startDate || undefined} onChange={set('endDate')} />}</Field>
                <Field label="Min price (₹)">{(p) => <input {...p} type="number" min="0" inputMode="decimal" className={inputClass} value={filters.minPrice} onChange={set('minPrice')} />}</Field>
                <Field label="Max price (₹)">{(p) => <input {...p} type="number" min="0" inputMode="decimal" className={inputClass} value={filters.maxPrice} onChange={set('maxPrice')} />}</Field>
              </div>
            </motion.div>
          ) : null}
        </AnimatePresence>
      </section>

      {state.error ? (
        <ErrorBanner>{state.error}</ErrorBanner>
      ) : state.loading && state.events.length === 0 ? (
        <Spinner label="Loading events" />
      ) : state.events.length === 0 ? (
        <EmptyState title={hasActiveFilters(filters) ? 'No events match those filters' : 'No upcoming events yet'}>
          {hasActiveFilters(filters) ? 'Try widening the dates or price range.' : 'Check back soon.'}
        </EmptyState>
      ) : (
        <motion.div
          className={`grid gap-6 sm:grid-cols-2 lg:grid-cols-3 ${state.loading ? 'opacity-60' : ''} transition-opacity`}
          initial="hidden"
          animate="visible"
          variants={{ visible: { transition: { staggerChildren: 0.04 } } }}
        >
          {state.events.map((event) => (
            <motion.div
              key={event.id}
              className="h-full"
              variants={{ hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0 } }}
              transition={{ duration: 0.3, ease: [0.25, 0.1, 0.25, 1] }}
            >
              <EventCard event={event} onBook={setBooking} />
            </motion.div>
          ))}
        </motion.div>
      )}

      <AnimatePresence>
        {booking ? <BookingDialog key={booking.id} event={booking} onConfirm={confirmBooking} onClose={() => setBooking(null)} /> : null}
      </AnimatePresence>
    </>
  )
}
