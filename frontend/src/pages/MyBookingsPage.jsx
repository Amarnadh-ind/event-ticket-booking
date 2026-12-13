import { AnimatePresence, motion } from 'framer-motion'
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router'

import { useAuth } from '../auth/AuthContext'
import { useToast } from '../components/Toast'
import { Button, EmptyState, ErrorBanner, Spinner } from '../components/ui'
import { canCancel } from '../lib/bookingRules'
import { formatDateTime, formatEventDate, formatPrice } from '../lib/format'

const STATUS_STYLES = {
  confirmed: 'bg-emerald-50 text-emerald-800',
  cancelled: 'bg-canvas text-muted',
}

function BookingRow({ booking, onCancel }) {
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const cancellable = canCancel(booking)
  const past = new Date(booking.event.date_time) <= new Date()

  async function cancel() {
    setBusy(true)
    setError(null)
    try {
      await onCancel(booking)
    } catch (err) {
      setError(err.message)
      setBusy(false)
      setConfirming(false)
    }
  }

  return (
    <li className="flex flex-col gap-4 px-5 py-5 sm:flex-row sm:items-center sm:px-6">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2.5">
          <h2 className="truncate text-[17px] font-semibold tracking-tight">{booking.event.name}</h2>
          <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${STATUS_STYLES[booking.status]}`}>
            {booking.status}
          </span>
          {past && booking.status === 'confirmed' ? (
            <span className="rounded-full bg-canvas px-2.5 py-0.5 text-xs font-medium text-muted">Past</span>
          ) : null}
        </div>
        <p className="mt-1 text-sm text-muted">
          {booking.event.venue} · {formatEventDate(booking.event.date_time)}
        </p>
        <p className="mt-1 text-sm">
          {booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'} ·{' '}
          <span className="font-semibold">{formatPrice(booking.total_price)}</span>
          <span className="text-muted"> · booked {formatDateTime(booking.booked_at)}</span>
        </p>
        {error ? <p role="alert" className="mt-2 text-sm text-red-700">{error}</p> : null}
      </div>

      {cancellable ? (
        <div className="flex items-center gap-2">
          {confirming ? (
            <>
              <Button size="sm" variant="ghost" onClick={() => setConfirming(false)} disabled={busy}>
                Keep
              </Button>
              <Button size="sm" variant="danger" onClick={cancel} disabled={busy}>
                {busy ? 'Cancelling…' : 'Yes, cancel booking'}
              </Button>
            </>
          ) : (
            <Button size="sm" variant="danger" onClick={() => setConfirming(true)}>
              Cancel
            </Button>
          )}
        </div>
      ) : null}
    </li>
  )
}

export default function MyBookingsPage() {
  const { api } = useAuth()
  const toast = useToast()
  const [state, setState] = useState({ bookings: [], loading: true, error: null })

  const load = useCallback(async () => {
    try {
      const bookings = await api.get('/api/bookings/me')
      setState({ bookings, loading: false, error: null })
    } catch (error) {
      setState({ bookings: [], loading: false, error: error.message })
    }
  }, [api])

  useEffect(() => {
    load()
  }, [load])

  async function cancelBooking(booking) {
    const updated = await api.post(`/api/bookings/${booking.id}/cancel`)
    setState((current) => ({
      ...current,
      bookings: current.bookings.map((b) => (b.id === updated.id ? updated : b)),
    }))
    toast(`Cancelled. ${updated.tickets} ${updated.tickets === 1 ? 'seat' : 'seats'} released.`)
  }

  return (
    <section className="pt-14 sm:pt-20">
      <h1 className="text-[40px] font-bold tracking-tight sm:text-[48px]">My bookings</h1>
      <p className="mt-2 text-[17px] text-muted">Everything you have booked, newest first.</p>

      <div className="mt-10">
        {state.loading ? (
          <Spinner label="Loading bookings" />
        ) : state.error ? (
          <ErrorBanner>{state.error}</ErrorBanner>
        ) : state.bookings.length === 0 ? (
          <EmptyState title="No bookings yet">
            <Link to="/" className="font-semibold text-accent hover:underline">
              Browse upcoming events
            </Link>
          </EmptyState>
        ) : (
          <motion.ul layout className="divide-y divide-hairline overflow-hidden rounded-3xl border border-hairline">
            <AnimatePresence initial={false}>
              {state.bookings.map((booking) => (
                <BookingRow key={booking.id} booking={booking} onCancel={cancelBooking} />
              ))}
            </AnimatePresence>
          </motion.ul>
        )}
      </div>
    </section>
  )
}
