import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { effectScope, nextTick, ref } from 'vue'

import { authService } from '../service'
import type { CnpjLookupResult } from '../types'
import { useCnpjLookup } from './useCnpjLookup'

const VALID = '11.222.333/0001-81'
const OTHER = '11.444.777/0001-61'

const found = (name: string): CnpjLookupResult => ({ status: 'found', corporate_name: name, trade_name: null, address: null })

let scope: ReturnType<typeof effectScope>

function setup(initial = '') {
  const cnpj = ref(initial)
  scope = effectScope()
  const lookup = scope.run(() => useCnpjLookup(cnpj))!
  return { cnpj, lookup }
}

/** Typing settles: the watcher runs, then the 400 ms wait passes and the answer arrives. */
async function settle(ms = 400): Promise<void> {
  await nextTick()
  await vi.advanceTimersByTimeAsync(ms)
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  scope.stop()
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useCnpjLookup', () => {
  it('waits for a complete valid CNPJ and asks once, 400 ms after the last keystroke', async () => {
    // Auth 22 case 3
    const spy = vi.spyOn(authService, 'lookupCnpj').mockResolvedValue(found('La Piazza Ltda.'))
    const { cnpj, lookup } = setup()

    cnpj.value = '11.222.333/0001'
    await settle()
    expect(spy).not.toHaveBeenCalled()

    cnpj.value = VALID
    await settle(399)
    expect(spy).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)

    expect(spy).toHaveBeenCalledTimes(1)
    expect(spy).toHaveBeenCalledWith('11222333000181')
    expect(lookup.state.value).toBe('found')
    expect(lookup.result.value?.corporate_name).toBe('La Piazza Ltda.')
  })

  it('shows loading while the answer does not arrive', async () => {
    vi.spyOn(authService, 'lookupCnpj').mockReturnValue(new Promise(() => {}))
    const { cnpj, lookup } = setup()

    cnpj.value = VALID
    await settle()

    expect(lookup.state.value).toBe('loading')
  })

  it('drops the answer of an older CNPJ that arrives after the new one was typed', async () => {
    // Auth 22 case 4
    let answerOld!: (result: CnpjLookupResult) => void
    vi.spyOn(authService, 'lookupCnpj')
      .mockReturnValueOnce(new Promise((resolve) => (answerOld = resolve)))
      .mockResolvedValueOnce(found('Nova Ltda.'))
    const { cnpj, lookup } = setup()

    cnpj.value = VALID
    await settle()
    cnpj.value = OTHER
    await settle()
    answerOld(found('Antiga Ltda.'))
    await vi.advanceTimersByTimeAsync(0)

    expect(lookup.state.value).toBe('found')
    expect(lookup.result.value?.corporate_name).toBe('Nova Ltda.')
  })

  it('turns a network error into "unavailable"', async () => {
    // Auth 22 case 5
    vi.spyOn(authService, 'lookupCnpj').mockRejectedValue(new Error('Network Error'))
    const { cnpj, lookup } = setup()

    cnpj.value = VALID
    await settle()

    expect(lookup.state.value).toBe('unavailable')
    expect(lookup.result.value).toBeNull()
  })

  it('goes back to idle when the CNPJ changes after a result', async () => {
    // Auth 22 §6.3: changing the CNPJ clears the notice until the new lookup
    vi.spyOn(authService, 'lookupCnpj').mockResolvedValue(found('La Piazza Ltda.'))
    const { cnpj, lookup } = setup()
    cnpj.value = VALID
    await settle()

    cnpj.value = '11.222.333/0001-8'
    await nextTick()

    expect(lookup.state.value).toBe('idle')
    expect(lookup.result.value).toBeNull()
  })
})
