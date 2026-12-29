import { afterEach, describe, expect, it, vi } from 'vitest'

import { resetDeviceSoundForTests, useDeviceSound } from './useDeviceSound'

afterEach(() => {
  resetDeviceSoundForTests()
  vi.unstubAllGlobals()
})

function fakeAudio() {
  const oscillators: { frequency: { value: number }; start: ReturnType<typeof vi.fn>; stop: ReturnType<typeof vi.fn> }[] = []
  class FakeContext {
    state = 'running'
    currentTime = 0
    destination = {}
    createOscillator() {
      const oscillator = { type: '', frequency: { value: 0 }, connect: vi.fn(), start: vi.fn(), stop: vi.fn() }
      oscillators.push(oscillator)
      return oscillator
    }
    createGain() {
      return { gain: { value: 0 }, connect: vi.fn() }
    }
    resume = vi.fn(() => Promise.resolve())
  }
  vi.stubGlobal('AudioContext', FakeContext)
  return oscillators
}

describe('useDeviceSound', () => {
  it('does not throw without Web Audio', () => {
    // case 26
    vi.stubGlobal('AudioContext', undefined)
    expect(() => useDeviceSound().play('ok')).not.toThrow()
    expect(() => useDeviceSound().play('refused')).not.toThrow()
  })

  it('plays one high beep for a reading and two low beeps for a refusal', () => {
    const oscillators = fakeAudio()
    const { play } = useDeviceSound()

    play('ok')
    expect(oscillators.map((oscillator) => oscillator.frequency.value)).toEqual([880])

    play('refused')
    expect(oscillators.slice(1).map((oscillator) => oscillator.frequency.value)).toEqual([220, 220])
    expect(oscillators[2]!.start).toHaveBeenCalledWith(0.22)
  })

  it('does not throw when the context fails', () => {
    vi.stubGlobal(
      'AudioContext',
      class {
        constructor() {
          throw new Error('not allowed')
        }
      },
    )
    expect(() => useDeviceSound().play('ok')).not.toThrow()
  })
})
