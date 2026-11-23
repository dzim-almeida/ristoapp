import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { isProxy } from 'vue'

import { importResult, manualLine } from './fixtures'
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

  it('adds and removes manual lines, and switching the mode clears the other one', () => {
    // Sales 13 · case 02
    const draft = usePostingDraftStore()
    draft.setPeriod({ start: '2026-11-10', end: '2026-11-17' })
    draft.setImport(importResult(), file())

    draft.setSource('manual')
    expect(draft.imported).toBeNull()
    expect(draft.file).toBeNull()
    expect(draft.period).toEqual({ start: '2026-11-10', end: '2026-11-17' })

    draft.addLine(manualLine({ id: 'a' }))
    draft.addLine(manualLine({ id: 'b' }))
    draft.addLine(manualLine({ id: 'a' }))
    expect(draft.manualLines.map((line) => line.id)).toEqual(['b', 'a'])
    draft.setQuantity('recipe:b', '2.000')
    expect(draft.manualLines[0]!.quantity).toBe('2.000')
    draft.removeLine('recipe:a')
    expect(draft.manualLines.map((line) => line.id)).toEqual(['b'])

    draft.setSource('file')
    expect(draft.manualLines).toEqual([])
    expect(draft.period).toEqual({ start: '2026-11-10', end: '2026-11-17' })

    draft.setSource('manual')
    draft.addLine(manualLine())
    draft.reset()
    expect(draft.manualLines).toEqual([])
    expect(draft.source).toBeNull()
  })
})
