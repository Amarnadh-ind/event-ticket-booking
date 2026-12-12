import { screen, waitFor, waitForElementToBeRemoved, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import { ApiError } from '../lib/api'
import { fakeApi, futureIso, renderWithApp } from '../test/renderWithApp'
import EventsPage from './EventsPage'

const ROCK = { id: 1, event_code: 'ROCK', name: 'Rock Night', venue: 'Arena', category: 'concert', date_time: futureIso(5), price: 500, seats_available: 10 }
const PYCON = { id: 2, event_code: 'PYCON', name: 'PyCon', venue: 'HICC', category: 'conference', date_time: futureIso(9), price: 3000, seats_available: 0 }

describe('EventsPage', () => {
  it('lists upcoming events from the API', async () => {
    renderWithApp(<EventsPage />, { api: fakeApi({ 'GET /api/events': [ROCK, PYCON] }) })

    expect(await screen.findByRole('heading', { name: 'Rock Night' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Sold out' })).toBeDisabled()
  })

  it('switches to the search endpoint with the chosen filters', async () => {
    const api = fakeApi({ 'GET /api/events': [ROCK, PYCON], 'GET /api/events/search': [PYCON] })
    renderWithApp(<EventsPage />, { api })
    await screen.findByRole('heading', { name: 'Rock Night' })

    await userEvent.click(screen.getByRole('button', { name: 'Conference' }))

    await waitFor(() => expect(screen.queryByRole('heading', { name: 'Rock Night' })).not.toBeInTheDocument())
    const search = api.calls.find((c) => c.url === '/api/events/search')
    expect(search.body).toEqual({ params: { category: 'conference' } })
  })

  it('shows an empty state when no event matches', async () => {
    renderWithApp(<EventsPage />, { api: fakeApi({ 'GET /api/events': [ROCK], 'GET /api/events/search': [] }) })
    await screen.findByRole('heading', { name: 'Rock Night' })

    await userEvent.type(screen.getByRole('searchbox'), 'opera')

    expect(await screen.findByText('No events match those filters')).toBeInTheDocument()
  })

  it('books tickets and confirms with a toast', async () => {
    const api = fakeApi({
      'GET /api/events': [ROCK],
      'POST /api/events/1/book': { id: 9, tickets: 2, event: ROCK },
    })
    renderWithApp(<EventsPage />, { api })

    await userEvent.click(await screen.findByRole('button', { name: 'Book' }))
    const dialog = screen.getByRole('dialog')
    await userEvent.click(within(dialog).getByRole('button', { name: /increase/i }))
    await userEvent.click(within(dialog).getByRole('button', { name: /confirm/i }))

    expect(await screen.findByText('Booked 2 tickets for Rock Night')).toBeInTheDocument()
    expect(api.calls.find((c) => c.method === 'POST').body).toEqual({ tickets: 2 })
    // The dialog leaves with an exit animation, so wait for it to finish.
    await waitForElementToBeRemoved(() => screen.queryByRole('dialog'))
  })

  it('shows a load failure instead of an empty page', async () => {
    renderWithApp(<EventsPage />, {
      api: fakeApi({ 'GET /api/events': new ApiError("Can't reach the server.", 0) }),
    })

    expect(await screen.findByRole('alert')).toHaveTextContent("Can't reach the server.")
  })
})
