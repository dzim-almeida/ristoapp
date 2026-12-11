import { describe, expect, it } from 'vitest'

import { createSaveTracker } from './useSaveTracker'

describe('createSaveTracker', () => {
  it('sums the items up: saving first, then error, then the last save', () => {
    // Stock-Count 10 · case 13
    const tracker = createSaveTracker('2026-11-24T10:40:00Z')
    expect(tracker.indicator.value).toBe('saved')
    expect(tracker.blocking.value).toBe(false)

    tracker.report('a', 'saving')
    tracker.report('b', 'error')
    tracker.report('c', 'saved', '2026-11-24T10:48:00Z')
    expect(tracker.indicator.value).toBe('saving')
    expect(tracker.blocking.value).toBe(true)

    tracker.report('a', 'saved', '2026-11-24T10:47:00Z')
    expect(tracker.indicator.value).toBe('error')
    expect(tracker.lastSavedAt.value).toBe('2026-11-24T10:48:00Z')

    tracker.report('b', 'dirty')
    expect(tracker.indicator.value).toBe('saved')
    expect(tracker.blocking.value).toBe(true)
    tracker.remove('b')
    expect(tracker.blocking.value).toBe(false)
  })

  it('shows nothing before the first save', () => {
    expect(createSaveTracker().indicator.value).toBeNull()
  })
})
