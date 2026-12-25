import { test, expect } from 'vitest'
import { stats } from './stats'
const r = (result) => ({ result, report: { accuracy: 50, counts: { Inaccuracy: 1 } } })
test('streaks and averages', () => {
  const s = stats([r('win'), r('win'), r('loss'), r('win')])
  expect([s.best, s.streak, s.pct, s.accuracy, s.common]).toEqual([2, 1, 75, 50, 'Inaccuracy'])
})
