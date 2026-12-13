import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { ApiError } from '../lib/api'
import BookingDialog from './BookingDialog'

function event(overrides = {}) {
  return {
    id: 7,
    name: 'Rock Night',
    venue: 'Hyderabad Arena',
    date_time: '2027-01-20T14:00:00Z',
    price: 1500,
    seats_available: 3,
    ...overrides,
  }
}

function renderDialog({ onConfirm = vi.fn().mockResolvedValue({}), onClose = vi.fn(), ...overrides } = {}) {
  render(<BookingDialog event={event(overrides)} onConfirm={onConfirm} onClose={onClose} />)
  return { onConfirm, onClose, input: screen.getByLabelText(/tickets/i) }
}

describe('BookingDialog', () => {
  it('opens as a labelled dialog starting at 1 ticket with the total shown', () => {
    const { input } = renderDialog()

    expect(screen.getByRole('dialog', { name: /rock night/i })).toBeInTheDocument()
    expect(input).toHaveValue('1')
    expect(screen.getByText('₹1,500')).toBeInTheDocument()
  })

  it('updates the total as the quantity changes', async () => {
    renderDialog()

    await userEvent.click(screen.getByRole('button', { name: /increase/i }))

    expect(screen.getByLabelText(/tickets/i)).toHaveValue('2')
    expect(screen.getByText('₹3,000')).toBeInTheDocument()
  })

  it('cannot step below 1 or above the seats left', async () => {
    renderDialog()
    const decrease = screen.getByRole('button', { name: /decrease/i })
    const increase = screen.getByRole('button', { name: /increase/i })

    expect(decrease).toBeDisabled()
    await userEvent.click(increase)
    await userEvent.click(increase)
    expect(increase).toBeDisabled()
    expect(screen.getByLabelText(/tickets/i)).toHaveValue('3')
  })

  it('shows a validation message and blocks confirming for typed invalid input', async () => {
    const { input, onConfirm } = renderDialog()

    await userEvent.clear(input)
    await userEvent.type(input, '7')

    expect(screen.getByRole('alert')).toHaveTextContent('Only 3 seats left')
    const confirm = screen.getByRole('button', { name: /confirm/i })
    expect(confirm).toBeDisabled()
    await userEvent.click(confirm)
    expect(onConfirm).not.toHaveBeenCalled()
  })

  it('confirms with the ticket count as a number', async () => {
    const { onConfirm } = renderDialog()

    await userEvent.click(screen.getByRole('button', { name: /increase/i }))
    await userEvent.click(screen.getByRole('button', { name: /confirm/i }))

    expect(onConfirm).toHaveBeenCalledWith(2)
  })

  it('disables confirming while the booking is in flight', async () => {
    let finish
    const onConfirm = vi.fn(() => new Promise((resolve) => { finish = resolve }))
    renderDialog({ onConfirm })

    await userEvent.click(screen.getByRole('button', { name: /confirm/i }))

    expect(screen.getByRole('button', { name: /booking/i })).toBeDisabled()
    finish({})
  })

  it("shows the server's reason when the booking is rejected", async () => {
    const onConfirm = vi.fn().mockRejectedValue(new ApiError('Only 1 seats available', 400))
    renderDialog({ onConfirm })

    await userEvent.click(screen.getByRole('button', { name: /confirm/i }))

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Only 1 seats available'))
    expect(screen.getByRole('button', { name: /confirm/i })).toBeEnabled()
  })

  it('closes from the Cancel button and the Escape key', async () => {
    const { onClose } = renderDialog()

    await userEvent.click(screen.getByRole('button', { name: /^cancel$/i }))
    await userEvent.keyboard('{Escape}')

    expect(onClose).toHaveBeenCalledTimes(2)
  })
})
