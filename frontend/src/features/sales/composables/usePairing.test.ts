import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { importResult, linkOf, pairingProduct, RECIPE_CALABRESA } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { PairingLink } from '../types'
import { usePairing } from './usePairing'

function setup() {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
  let pairing!: ReturnType<typeof usePairing>
  mount(
    defineComponent({
      setup: () => {
        pairing = usePairing()
        return () => null
      },
    }),
    { global: { plugins: [router] } },
  )
  return pairing
}

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => vi.restoreAllMocks())

describe('usePairing', () => {
  it('keeps each row busy until its own save ends', async () => {
    // Code review of Sales 12: one busy key freed the first row when the second save ended
    const first = pairingProduct({ code: '1', key: '1', name: 'PIZZA G' })
    const second = pairingProduct({ code: '2', key: '2', name: 'PIZZA M' })
    const draft = usePostingDraftStore()
    draft.setImport(importResult(), new File(['x'], 'curva.csv'))
    draft.setPairing([first, second])
    const answers: Record<string, (link: PairingLink) => void> = {}
    vi.spyOn(salesService, 'saveLink').mockImplementation(
      (body) => new Promise((resolve) => (answers[body.code] = resolve)),
    )
    const pairing = setup()
    const target = { target_kind: 'recipe' as const, recipe_id: RECIPE_CALABRESA.id }

    const savingFirst = pairing.link(first, target)
    const savingSecond = pairing.link(second, target)
    expect(pairing.busyKeys.value).toEqual(['1', '2'])

    answers['2']!(linkOf(second, { recipe: RECIPE_CALABRESA }))
    await savingSecond
    await flushPromises()
    expect(pairing.busyKeys.value).toEqual(['1'])

    answers['1']!(linkOf(first, { recipe: RECIPE_CALABRESA }))
    await savingFirst
    expect(pairing.busyKeys.value).toEqual([])
  })
})
