import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { isProxy } from 'vue'

import { importResult } from './fixtures'
import { usePostingDraftStore } from './store'

const file = () => new File(['codigo;nome;quantidade'], 'curva.csv', { type: 'text/csv' })

describe('usePostingDraftStore', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    sessionStorage.clear()
  })

  it('keeps the import and the file, and empties both on reset', () => {
    // Sales 11 · case 01
    const draft = usePostingDraftStore()
    const upload = file()

    draft.setImport(importResult(), upload)

    expect(draft.source).toBe('file')
    expect(draft.imported?.rows).toHaveLength(3)
    expect(draft.file).toBe(upload)
    expect(isProxy(draft.file)).toBe(false)
    expect(draft.hasImport).toBe(true)

    draft.reset()
    expect(draft.imported).toBeNull()
    expect(draft.file).toBeNull()
    expect(draft.period).toBeNull()
    expect(draft.hasImport).toBe(false)
  })

  it('writes nothing in the browser storage', () => {
    // Sales 11 · case 02 (ADR-002, decision 9)
    usePostingDraftStore().setImport(importResult(), file())

    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(0)
  })

  it('keeps the period', () => {
    // Sales 11 · case 03
    const draft = usePostingDraftStore()
    draft.setPeriod({ start: '2026-11-10', end: '2026-11-17' })

    expect(draft.period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
  })
})
