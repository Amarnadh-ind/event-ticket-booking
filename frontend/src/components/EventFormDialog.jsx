import { useState } from 'react'

import { emptyEventForm, eventToForm, formToPayload, validateEventForm } from '../lib/eventForm'
import { CATEGORY_LABELS } from '../lib/format'
import Modal from './Modal'
import { Button, ErrorBanner, Field, inputClass } from './ui'

export default function EventFormDialog({ event, onSave, onClose }) {
  const editing = Boolean(event)
  const [form, setForm] = useState(() => (editing ? eventToForm(event) : emptyEventForm()))
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState(null)
  const [busy, setBusy] = useState(false)

  const set = (key) => (e) => {
    setForm((current) => ({ ...current, [key]: e.target.value }))
    setErrors((current) => ({ ...current, [key]: undefined }))
  }

  async function submit(e) {
    e.preventDefault()
    const found = validateEventForm(form, new Date(), { editing })
    setErrors(found)
    if (Object.keys(found).length > 0) return
    setBusy(true)
    setServerError(null)
    try {
      await onSave(formToPayload(form, { editing }))
    } catch (error) {
      // A duplicate code is a field problem, so show it next to the field.
      if (error.status === 409) setErrors({ event_code: error.message })
      else setServerError(error.message)
      setBusy(false)
    }
  }

  const text = (key, label, extra = {}) => (
    <Field label={label} error={errors[key]}>
      {(p) => <input {...p} className={inputClass} value={form[key]} onChange={set(key)} {...extra} />}
    </Field>
  )

  return (
    <Modal as="form" title={editing ? 'Edit event' : 'New event'} onClose={onClose} onSubmit={submit} noValidate>
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {text('name', 'Name', { autoFocus: true })}
        {text('event_code', 'Event code', { placeholder: 'ROCK-2027', className: `${inputClass} uppercase` })}
        {text('venue', 'Venue')}
        <Field label="Category">
          {(p) => (
            <select {...p} className={inputClass} value={form.category} onChange={set('category')}>
              {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          )}
        </Field>
        {text('date_time', 'Date and time', { type: 'datetime-local' })}
        {text('price', 'Ticket price (₹)', { type: 'number', min: '0', step: '0.01', inputMode: 'decimal' })}
        {editing ? (
          <p className="self-end text-[13px] text-muted sm:col-span-2">
            Seats ({event.seats_available} left) change through bookings and Add seats, so an edit never overwrites tickets sold meanwhile.
          </p>
        ) : (
          text('seats_available', 'Seats', { type: 'number', min: '0', step: '1', inputMode: 'numeric' })
        )}
      </div>

      {serverError ? <div className="mt-4"><ErrorBanner>{serverError}</ErrorBanner></div> : null}

      <div className="mt-7 flex justify-end gap-3">
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
        <Button type="submit" disabled={busy}>
          {busy ? 'Saving…' : editing ? 'Save changes' : 'Create event'}
        </Button>
      </div>
    </Modal>
  )
}
