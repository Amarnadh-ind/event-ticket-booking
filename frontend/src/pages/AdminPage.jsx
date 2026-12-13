import { AnimatePresence } from 'framer-motion'
import { useCallback, useEffect, useState } from 'react'

import { useAuth } from '../auth/AuthContext'
import AddSeatsDialog from '../components/AddSeatsDialog'
import EventFormDialog from '../components/EventFormDialog'
import { useToast } from '../components/Toast'
import { Button, EmptyState, ErrorBanner, Spinner } from '../components/ui'
import { CATEGORY_LABELS, formatEventDate, formatPrice } from '../lib/format'

function DeleteControl({ event, onDelete }) {
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)

  async function confirm() {
    setBusy(true)
    try {
      await onDelete(event)
    } finally {
      setBusy(false)
      setConfirming(false)
    }
  }

  if (!confirming) {
    return (
      <Button size="sm" variant="danger" onClick={() => setConfirming(true)}>
        Delete
      </Button>
    )
  }
  return (
    <span className="flex gap-1.5">
      <Button size="sm" variant="ghost" onClick={() => setConfirming(false)} disabled={busy}>
        Keep
      </Button>
      <Button size="sm" variant="danger" onClick={confirm} disabled={busy}>
        {busy ? 'Deleting…' : 'Confirm delete'}
      </Button>
    </span>
  )
}

export default function AdminPage() {
  const { api } = useAuth()
  const toast = useToast()
  const [state, setState] = useState({ events: [], loading: true, error: null })
  const [dialog, setDialog] = useState(null) // { kind: 'create' | 'edit' | 'seats', event? }
  const [actionError, setActionError] = useState(null)

  const load = useCallback(async () => {
    try {
      setState({ events: await api.get('/api/events'), loading: false, error: null })
    } catch (error) {
      setState({ events: [], loading: false, error: error.message })
    }
  }, [api])

  useEffect(() => {
    load()
  }, [load])

  const close = () => setDialog(null)

  async function save(payload) {
    if (dialog.kind === 'edit') {
      await api.put(`/api/events/${dialog.event.id}`, payload)
      toast('Event updated')
    } else {
      await api.post('/api/events', payload)
      toast('Event created')
    }
    close()
    load()
  }

  async function addSeats(seats) {
    await api.post(`/api/events/${dialog.event.id}/add-seats`, { seats })
    toast(`Added ${seats} ${seats === 1 ? 'seat' : 'seats'}`)
    close()
    load()
  }

  async function remove(event) {
    setActionError(null)
    try {
      await api.delete(`/api/events/${event.id}`)
      toast('Event deleted')
      load()
    } catch (error) {
      setActionError(`${event.name}: ${error.message}`)
    }
  }

  return (
    <section className="pt-14 sm:pt-20">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-[40px] font-bold tracking-tight sm:text-[48px]">Manage events</h1>
          <p className="mt-2 text-[17px] text-muted">Create, edit and restock upcoming events.</p>
        </div>
        <Button onClick={() => setDialog({ kind: 'create' })}>New event</Button>
      </div>

      {actionError ? <div className="mt-6"><ErrorBanner>{actionError}</ErrorBanner></div> : null}

      <div className="mt-10">
        {state.loading ? (
          <Spinner label="Loading events" />
        ) : state.error ? (
          <ErrorBanner>{state.error}</ErrorBanner>
        ) : state.events.length === 0 ? (
          <EmptyState title="No upcoming events">Create the first one with New event.</EmptyState>
        ) : (
          <ul className="divide-y divide-hairline overflow-hidden rounded-3xl border border-hairline">
            {state.events.map((event) => (
              <li key={event.id} className="flex flex-col gap-4 px-5 py-5 lg:flex-row lg:items-center lg:px-6">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h2 className="text-[17px] font-semibold tracking-tight">{event.name}</h2>
                    <span className="rounded-full bg-canvas px-2.5 py-0.5 font-mono text-xs text-muted">{event.event_code}</span>
                  </div>
                  <p className="mt-1 text-sm text-muted">
                    {CATEGORY_LABELS[event.category]} · {event.venue} · {formatEventDate(event.date_time)}
                  </p>
                  <p className="mt-1 text-sm">
                    <span className="font-semibold">{formatPrice(event.price)}</span>
                    <span className={event.seats_available === 0 ? 'font-medium text-red-700' : 'text-muted'}>
                      {' '}· {event.seats_available === 0 ? 'Sold out' : `${event.seats_available} seats left`}
                    </span>
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" variant="secondary" onClick={() => setDialog({ kind: 'seats', event })}>
                    Add seats
                  </Button>
                  <Button size="sm" variant="secondary" onClick={() => setDialog({ kind: 'edit', event })}>
                    Edit
                  </Button>
                  <DeleteControl event={event} onDelete={remove} />
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      <AnimatePresence>
        {dialog?.kind === 'seats' ? (
          <AddSeatsDialog key="seats" event={dialog.event} onSave={addSeats} onClose={close} />
        ) : dialog ? (
          <EventFormDialog key={dialog.kind} event={dialog.event} onSave={save} onClose={close} />
        ) : null}
      </AnimatePresence>
    </section>
  )
}
