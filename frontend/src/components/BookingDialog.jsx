import { motion } from 'framer-motion'
import { useEffect, useId, useRef, useState } from 'react'

import { validateTicketCount } from '../lib/bookingRules'
import { formatEventDate, formatPrice } from '../lib/format'

export default function BookingDialog({ event, onConfirm, onClose }) {
  const [quantity, setQuantity] = useState('1')
  const [submitting, setSubmitting] = useState(false)
  const [serverError, setServerError] = useState(null)
  const titleId = useId()
  const inputId = useId()
  const inputRef = useRef(null)

  const validationError = validateTicketCount(quantity, event.seats_available)
  const count = validationError ? null : Number(quantity)

  // Latest onClose via a ref so the effect runs once: re-running it on every
  // parent render would steal focus back to the input mid-interaction.
  const onCloseRef = useRef(onClose)
  onCloseRef.current = onClose

  useEffect(() => {
    inputRef.current?.focus()
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onCloseRef.current()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [])

  function changeQuantity(next) {
    setServerError(null)
    setQuantity(next)
  }

  function step(delta) {
    const current = Number.parseInt(quantity, 10) || 0
    const next = Math.min(Math.max(current + delta, 1), event.seats_available)
    changeQuantity(String(next))
  }

  async function confirm(e) {
    e.preventDefault()
    if (count === null || submitting) return
    setSubmitting(true)
    setServerError(null)
    try {
      await onConfirm(count)
    } catch (error) {
      setServerError(error.message)
    } finally {
      setSubmitting(false)
    }
  }

  const message = validationError ?? serverError
  const current = Number.parseInt(quantity, 10)

  return (
    <motion.div
      className="fixed inset-0 z-50 flex items-end justify-center bg-black/30 p-4 backdrop-blur-sm sm:items-center"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <motion.form
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        onSubmit={confirm}
        className="w-full max-w-md rounded-3xl bg-white p-7 shadow-[0_24px_64px_rgba(0,0,0,0.16)]"
        initial={{ y: 24, opacity: 0, scale: 0.98 }}
        animate={{ y: 0, opacity: 1, scale: 1 }}
        exit={{ y: 16, opacity: 0 }}
        transition={{ duration: 0.25, ease: [0.25, 0.1, 0.25, 1] }}
      >
        <p className="text-sm text-muted">{formatEventDate(event.date_time)}</p>
        <h2 id={titleId} className="mt-1 text-2xl font-semibold tracking-tight">
          {event.name}
        </h2>
        <p className="text-sm text-muted">{event.venue}</p>

        <label htmlFor={inputId} className="mt-7 block text-sm font-medium">
          Tickets
        </label>
        <div className="mt-2 flex items-center gap-3">
          <button
            type="button"
            aria-label="Decrease quantity"
            onClick={() => step(-1)}
            disabled={!(current > 1)}
            className="grid size-11 place-items-center rounded-full border border-hairline text-xl transition active:scale-95 disabled:opacity-40"
          >
            −
          </button>
          <input
            id={inputId}
            ref={inputRef}
            inputMode="numeric"
            autoComplete="off"
            value={quantity}
            onChange={(e) => changeQuantity(e.target.value)}
            aria-invalid={Boolean(validationError)}
            className="h-11 w-20 rounded-xl border border-hairline text-center text-lg font-semibold outline-none focus:border-accent focus:ring-4 focus:ring-accent/15"
          />
          <button
            type="button"
            aria-label="Increase quantity"
            onClick={() => step(1)}
            disabled={!(current < event.seats_available)}
            className="grid size-11 place-items-center rounded-full border border-hairline text-xl transition active:scale-95 disabled:opacity-40"
          >
            +
          </button>
          <span className="ml-auto text-sm text-muted">{event.seats_available} available</span>
        </div>

        <div className="mt-6 flex items-baseline justify-between border-t border-hairline pt-5">
          <span className="text-sm text-muted">Total</span>
          <span className="text-2xl font-semibold tracking-tight">
            {count === null ? '—' : formatPrice(event.price * count)}
          </span>
        </div>

        <p role="alert" className="mt-3 min-h-5 text-sm text-red-700">
          {message}
        </p>

        <div className="mt-4 flex gap-3">
          <button
            type="button"
            onClick={onClose}
            className="flex-1 rounded-full border border-hairline py-3 text-sm font-semibold transition active:scale-[0.98]"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={count === null || submitting}
            className="flex-1 rounded-full bg-accent py-3 text-sm font-semibold text-white transition hover:bg-accent-hover active:scale-[0.98] disabled:opacity-50"
          >
            {submitting ? 'Booking…' : 'Confirm booking'}
          </button>
        </div>
      </motion.form>
    </motion.div>
  )
}
