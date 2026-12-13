import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import { fakeApi, futureIso, renderWithApp } from '../test/renderWithApp'
import MyBookingsPage from './MyBookingsPage'

const EVENT = { id: 1, name: 'Rock Night', venue: 'Arena', date_time: futureIso(5) }
const PAST_EVENT = { id: 2, name: 'Old Gig', venue: 'Club', date_time: futureIso(-5) }

function booking(overrides) {
  return { id: 1, tickets: 2, total_price: 1000, status: 'confirmed', booked_at: futureIso(-1), event: EVENT, ...overrides }
}

describe('MyBookingsPage', () => {
  it('offers Cancel only where cancelling is still allowed', async () => {
    renderWithApp(<MyBookingsPage />, {
      api: fakeApi({
        'GET /api/bookings/me': [
          booking({ id: 1 }),
          booking({ id: 2, status: 'cancelled' }),
          booking({ id: 3, event: PAST_EVENT }),
        ],
      }),
    })

    await screen.findAllByText('Rock Night')
    expect(screen.getAllByRole('button', { name: 'Cancel' })).toHaveLength(1)
  })

  it('cancels after a second confirmation and shows the new status', async () => {
    const api = fakeApi({
      'GET /api/bookings/me': [booking({ id: 1 })],
      'POST /api/bookings/1/cancel': booking({ id: 1, status: 'cancelled' }),
    })
    renderWithApp(<MyBookingsPage />, { api })

    await userEvent.click(await screen.findByRole('button', { name: 'Cancel' }))
    expect(api.calls.some((c) => c.method === 'POST')).toBe(false)
    await userEvent.click(screen.getByRole('button', { name: /yes, cancel/i }))

    expect(await screen.findByText('cancelled')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Cancel' })).not.toBeInTheDocument()
  })

  it('shows an empty state with a way back to events', async () => {
    renderWithApp(<MyBookingsPage />, { api: fakeApi({ 'GET /api/bookings/me': [] }) })

    expect(await screen.findByRole('link', { name: /browse upcoming events/i })).toBeInTheDocument()
  })
})
