const FILTER_KEYS = ['name', 'venue', 'category', 'startDate', 'endDate', 'minPrice', 'maxPrice']

/** Form filter state → query params for GET /api/events/search, blanks dropped. */
export function toSearchParams(filters) {
  const params = {}
  for (const key of FILTER_KEYS) {
    const value = String(filters[key] ?? '').trim()
    if (value === '' || (key === 'category' && value === 'all')) continue
    params[key] = value
  }
  return params
}

export function hasActiveFilters(filters) {
  return Object.keys(toSearchParams(filters)).length > 0
}
