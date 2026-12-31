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

  it('adds and removes manual lines', () => {
    // Sales 13 · case 02
    const draft = usePostingDraftStore()

    draft.addLine(manualLine({ id: 'a' }))
    draft.addLine(manualLine({ id: 'b' }))
    draft.addLine(manualLine({ id: 'a' }))
    expect(draft.manualLines.map((line) => line.id)).toEqual(['b', 'a'])
    draft.setQuantity('recipe:b', '2.000')
    expect(draft.manualLines[0]!.quantity).toBe('2.000')
    draft.removeLine('recipe:a')
    expect(draft.manualLines.map((line) => line.id)).toEqual(['b'])
  })

  it('keeps everything when the mode is switched, both ways', () => {
    // Sales 37 · case 01 (decision 248)
    const draft = usePostingDraftStore()
    draft.setPeriod({ start: '2026-11-10', end: '2026-11-17' })
    draft.setImport(importResult(), file())

    draft.setSource('manual')
    expect(draft.imported?.rows).toHaveLength(3)
    draft.addLine(manualLine())
    draft.setManualRevenue('2800.00')
    expect(draft.file).not.toBeNull()

    draft.setSource('file')
    expect(draft.manualLines).toHaveLength(1)
    expect(draft.manualRevenue).toBe('2800.00')
    expect(draft.period).toEqual({ start: '2026-11-10', end: '2026-11-17' })
  })

  it('clears only the mode that was posted, and the period', () => {
    // Sales 37 · case 01
    const draft = usePostingDraftStore()
    const fill = () => {
      draft.setPeriod({ start: '2026-11-10', end: '2026-11-17' })
      draft.setImport(importResult(), file())
      draft.addLine(manualLine())
      draft.setManualRevenue('2800.00')
    }

    fill()
    draft.resetSource('file')
    expect([draft.imported, draft.file, draft.period]).toEqual([null, null, null])
    expect(draft.manualLines).toHaveLength(1)

    fill()
    draft.resetSource('manual')
    expect(draft.imported).not.toBeNull()
    expect([draft.manualLines, draft.manualRevenue, draft.period]).toEqual([[], null, null])
  })

  it('forgets everything on reset', () => {
    // Sales 37 · case 01
    const draft = usePostingDraftStore()
    draft.setImport(importResult(), file())
    draft.addLine(manualLine())
    draft.setManualRevenue('2800.00')
    draft.setRefused({ file: file(), headers: ['a'], detected: {} })

    draft.reset()

    expect([draft.imported, draft.refused, draft.manualLines, draft.manualRevenue, draft.source, draft.period]).toEqual([
      null, null, [], null, null, null,
    ])
  })

  it('says whether there is something a reload would lose', () => {
    // Sales 37 · case 01: a file read, a line or a typed total, in either mode
    const draft = usePostingDraftStore()
    draft.setPeriod({ start: '2026-11-10', end: '2026-11-17' })
    expect(draft.hasContent).toBe(false)

    draft.setImport(importResult(), file())
    expect(draft.hasContent).toBe(true)
    draft.reset()

    draft.addLine(manualLine())
    expect(draft.hasContent).toBe(true)
    draft.reset()

    draft.setManualRevenue('  ')
    expect(draft.hasContent).toBe(false)
    draft.setManualRevenue('10.00')
    expect(draft.hasContent).toBe(true)
  })
})

describe('usePostingDraftStore: the total of the manual entry (Sales 29)', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('keeps the total while the period, the mode or the file change', () => {
    // Sales 29 · case 03; Sales 37 (decision 248)
    const draft = usePostingDraftStore()
    draft.setSource('manual')
    draft.setManualRevenue('2800.00')

    draft.setPeriod({ start: '2026-11-09', end: '2026-11-15' })
    draft.setSource('file')
    draft.setImport(importResult(), file())
    expect(draft.manualRevenue).toBe('2800.00')

    draft.reset()
    expect(draft.manualRevenue).toBeNull()
  })
})
