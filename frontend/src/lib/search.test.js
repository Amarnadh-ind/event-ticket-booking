import { describe, expect, it } from 'vitest'

import { hasActiveFilters, toSearchParams } from './search'

describe('toSearchParams', () => {
  it('maps form filters to the API query names, dropping empty ones', () => {
    const params = toSearchParams({
      name: '  rock ',
      venue: '',
      category: 'concert',
      startDate: '2027-01-01',
      endDate: '',
      minPrice: '500',
      maxPrice: '',
    })

    expect(params).toEqual({ name: 'rock', category: 'concert', startDate: '2027-01-01', minPrice: '500' })
  })

  it('treats "all" as no category filter', () => {
    expect(toSearchParams({ category: 'all' })).toEqual({})
  })

  it('returns an empty object when nothing is set', () => {
    expect(toSearchParams({})).toEqual({})
  })
})

describe('hasActiveFilters', () => {
  it('is false for blank filters and true once any is set', () => {
    expect(hasActiveFilters({ name: ' ', category: 'all' })).toBe(false)
    expect(hasActiveFilters({ maxPrice: '900' })).toBe(true)
  })
})
