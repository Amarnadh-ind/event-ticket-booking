import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import { ApiError } from '../lib/api'
import { fakeApi, futureIso, renderWithApp } from '../test/renderWithApp'
import AdminPage from './AdminPage'

const ADMIN = { id: 1, name: 'Admin', role: 'admin' }
const ROCK = { id: 7, event_code: 'ROCK', name: 'Rock Night', venue: 'Arena', category: 'concert', date_time: futureIso(5), price: 500, seats_available: 10 }

function rowFor(name) {
  return screen.getByRole('heading', { name }).closest('li')
}

describe('AdminPage', () => {
  it('shows the API reason when a delete is blocked by bookings', async () => {
    const api = fakeApi({
      'GET /api/events': [ROCK],
      'DELETE /api/events/7': new ApiError('Event has confirmed bookings; they must be cancelled before it can be deleted', 409),
    })
    renderWithApp(<AdminPage />, { api, user: ADMIN })
    await screen.findByRole('heading', { name: 'Rock Night' })

    await userEvent.click(within(rowFor('Rock Night')).getByRole('button', { name: 'Delete' }))
    await userEvent.click(screen.getByRole('button', { name: 'Confirm delete' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Rock Night: Event has confirmed bookings')
  })

  it('shows a duplicate event code next to the code field', async () => {
    const api = fakeApi({
      'GET /api/events': [ROCK],
      'POST /api/events': new ApiError("Event code 'ROCK' already exists", 409),
    })
    renderWithApp(<AdminPage />, { api, user: ADMIN })
    await screen.findByRole('heading', { name: 'Rock Night' })

    await userEvent.click(screen.getByRole('button', { name: 'New event' }))
    await userEvent.type(screen.getByLabelText('Name'), 'Another')
    await userEvent.type(screen.getByLabelText('Event code'), 'rock')
    await userEvent.type(screen.getByLabelText('Venue'), 'Hall')
    await userEvent.type(screen.getByLabelText('Date and time'), '2099-01-01T10:00')
    await userEvent.type(screen.getByLabelText('Ticket price (₹)'), '100')
    await userEvent.type(screen.getByLabelText('Seats'), '10')
    await userEvent.click(screen.getByRole('button', { name: 'Create event' }))

    expect(await screen.findByText("Event code 'ROCK' already exists")).toBeInTheDocument()
    expect(screen.getByLabelText('Event code')).toHaveAttribute('aria-invalid', 'true')
  })

  it('adds seats and refreshes the list', async () => {
    let seats = 10
    const api = fakeApi({
      'GET /api/events': () => [{ ...ROCK, seats_available: seats }],
      'POST /api/events/7/add-seats': (body) => {
        seats += body.seats
        return { ...ROCK, seats_available: seats }
      },
    })
    renderWithApp(<AdminPage />, { api, user: ADMIN })
    await screen.findByRole('heading', { name: 'Rock Night' })

    await userEvent.click(within(rowFor('Rock Night')).getByRole('button', { name: 'Add seats' }))
    await userEvent.type(screen.getByLabelText('Seats to add'), '15')
    await userEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Add seats' }))

    expect(await screen.findByText(/25 seats left/)).toBeInTheDocument()
  })
})
