import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import EventCard from './EventCard'

const NOW = new Date('2027-01-10T12:00:00Z')

function event(overrides = {}) {
  return {
    id: 7,
    event_code: 'ROCK-2027',
    name: 'Rock Night',
    venue: 'Hyderabad Arena',
    category: 'concert',
    date_time: '2027-01-20T14:00:00Z',
    price: 1500.5,
    seats_available: 42,
    ...overrides,
  }
}

function renderCard(overrides, onBook = vi.fn()) {
  render(<EventCard event={event(overrides)} now={NOW} onBook={onBook} />)
  return onBook
}

describe('EventCard', () => {
  it('shows the event details with the price in rupees', () => {
    renderCard()

    expect(screen.getByRole('heading', { name: 'Rock Night' })).toBeInTheDocument()
    expect(screen.getByText(/Hyderabad Arena/)).toBeInTheDocument()
    expect(screen.getByText('₹1,500.50')).toBeInTheDocument()
    expect(screen.getByText(/concert/i)).toBeInTheDocument()
    expect(screen.getByText('42 seats left')).toBeInTheDocument()
  })

  it('uses the singular for the last seat', () => {
    renderCard({ seats_available: 1 })

    expect(screen.getByText('1 seat left')).toBeInTheDocument()
  })

  it('calls onBook with the event when Book is pressed', async () => {
    const onBook = renderCard()

    await userEvent.click(screen.getByRole('button', { name: /book/i }))

    expect(onBook).toHaveBeenCalledWith(expect.objectContaining({ id: 7 }))
  })

  it('disables Book and says so when the event is sold out', async () => {
    const onBook = renderCard({ seats_available: 0 })

    const button = screen.getByRole('button', { name: /sold out/i })
    expect(button).toBeDisabled()
    await userEvent.click(button)
    expect(onBook).not.toHaveBeenCalled()
  })

  it('disables Book and says so when the event has started', () => {
    renderCard({ date_time: '2027-01-10T11:00:00Z' })

    expect(screen.getByRole('button', { name: /started/i })).toBeDisabled()
  })
})
