import { describe, expect, it } from 'vitest'
import { money, sportLabel, timeOf } from './format'

describe('format helpers', () => {
  it('shows money with the taka sign', () => {
    expect(money('1500.00')).toBe('৳1,500')
    expect(money(null)).toBe('৳0')
  })

  it('shows times in Dhaka time whatever the browser zone is', () => {
    // 12:00 UTC is 18:00 in Dhaka (UTC+6)
    expect(timeOf('2027-01-05T12:00:00Z')).toBe('18:00')
  })

  it('names sports for people', () => {
    expect(sportLabel('futsal')).toBe('Futsal')
  })
})
