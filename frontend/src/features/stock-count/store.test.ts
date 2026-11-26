import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'

import { useRoutineDraftStore } from './store'

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  sessionStorage.clear()
})

describe('useRoutineDraftStore', () => {
  it('keeps the form in memory only, gives it back once and clears it', () => {
    // Stock-Count 09 · case 11
    const store = useRoutineDraftStore()
    const values = { name: 'Contagem de Bebidas' } as never

    store.keep({ mode: 'edit', routineId: 'r1', values })
    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(0)

    expect(store.take('edit', 'r1')).toEqual({ mode: 'edit', routineId: 'r1', values })
    expect(store.take('edit', 'r1')).toBeNull()
  })

  it('gives nothing back to another form', () => {
    const store = useRoutineDraftStore()
    store.keep({ mode: 'new', routineId: null, values: {} as never })

    expect(store.take('edit', 'r1')).toBeNull()
    expect(store.take('new', null)).toBeNull()
  })

  it('clears on demand', () => {
    const store = useRoutineDraftStore()
    store.keep({ mode: 'new', routineId: null, values: {} as never })
    store.clear()

    expect(store.take('new', null)).toBeNull()
  })
})
