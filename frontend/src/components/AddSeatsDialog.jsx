import { useState } from 'react'

import Modal from './Modal'
import { Button, ErrorBanner, Field, inputClass } from './ui'

const WHOLE_POSITIVE = /^[1-9]\d*$/

export default function AddSeatsDialog({ event, onSave, onClose }) {
  const [seats, setSeats] = useState('')
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const valid = WHOLE_POSITIVE.test(seats.trim())

  async function submit(e) {
    e.preventDefault()
    if (!valid) {
      setError('Enter a whole number of seats, at least 1')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await onSave(Number(seats))
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Modal as="form" title="Add seats" onClose={onClose} onSubmit={submit} noValidate>
      <p className="mt-1 text-sm text-muted">
        {event.name} currently has {event.seats_available} {event.seats_available === 1 ? 'seat' : 'seats'} left.
      </p>
      <Field label="Seats to add" className="mt-6">
        {(p) => (
          <input
            {...p}
            autoFocus
            inputMode="numeric"
            className={inputClass}
            value={seats}
            onChange={(e) => {
              setSeats(e.target.value)
              setError(null)
            }}
          />
        )}
      </Field>
      {valid ? (
        <p className="mt-2 text-sm text-muted">New total: {event.seats_available + Number(seats)} seats</p>
      ) : null}
      {error ? <div className="mt-4"><ErrorBanner>{error}</ErrorBanner></div> : null}
      <div className="mt-7 flex justify-end gap-3">
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
        <Button type="submit" disabled={busy}>
          {busy ? 'Adding…' : 'Add seats'}
        </Button>
      </div>
    </Modal>
  )
}
