import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { effectScope, nextTick, ref } from 'vue'

import { useIdleCountdown } from './useIdleCountdown'

beforeEach(() => vi.useFakeTimers())
afterEach(() => vi.useRealTimers())

function setup(seconds = 60) {
  const active = ref(true)
  const paused = ref(false)
  const onExpire = vi.fn()
  const scope = effectScope()
  const countdown = scope.run(() => useIdleCountdown(seconds, onExpire, { active, paused }))!
  return { active, paused, onExpire, countdown, scope }
}

describe('useIdleCountdown', () => {
  it('expires after 60 s without activity', () => {
    // case 27
    const { onExpire, countdown } = setup()
    vi.advanceTimersByTime(59_000)
    expect(countdown.left.value).toBe(1)
    expect(onExpire).not.toHaveBeenCalled()
    vi.advanceTimersByTime(1_000)
    expect(onExpire).toHaveBeenCalledTimes(1)
  })

  it('starts over with activity', () => {
    const { onExpire, countdown } = setup()
    vi.advanceTimersByTime(50_000)
    countdown.restart()
    expect(countdown.left.value).toBe(60)
    vi.advanceTimersByTime(50_000)
    expect(onExpire).not.toHaveBeenCalled()
  })

  it('pauses while writing and gives the whole time back after', async () => {
    const { onExpire, countdown, paused } = setup()
    vi.advanceTimersByTime(30_000)
    paused.value = true
    await nextTick()
    vi.advanceTimersByTime(120_000)
    expect(onExpire).not.toHaveBeenCalled()
    paused.value = false
    await nextTick()
    expect(countdown.left.value).toBe(60)
  })

  it('stops when the dialog closes', async () => {
    const { onExpire, active } = setup()
    active.value = false
    await nextTick()
    vi.advanceTimersByTime(120_000)
    expect(onExpire).not.toHaveBeenCalled()
  })
})
