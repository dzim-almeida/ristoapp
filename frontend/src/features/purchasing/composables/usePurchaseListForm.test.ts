import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick, ref } from 'vue'

import { option, purchaseListDetail, TINS_REF } from '../purchase.fixtures'
import type { PurchaseListDetail } from '../types'
import { usePurchaseListForm } from './usePurchaseListForm'

const empty = () => usePurchaseListForm(ref<PurchaseListDetail | null>(null))

beforeEach(() => {
  vi.useFakeTimers()
  vi.setSystemTime(new Date('2026-12-19T15:00:00Z'))
})
afterEach(() => vi.useRealTimers())

describe('usePurchaseListForm (Purchasing 16 §8.4)', () => {
  it('starts a new list Ativa, weekly with no day, starting today, with no items and not dirty', () => {
    // case 14
    const form = empty()

    expect(form.values).toMatchObject({ name: '', status: 'active', frequency: 'weekly', weekdays: [], startsOn: '2026-12-19', startsOnChanged: false, items: [] })
    expect(form.isDirty.value).toBe(false)
    expect(form.preview.value).toEqual([])
  })

  it('addItem refuses the repeated one and the 101st; pendingItemIds brings only the new ones', () => {
    // case 15
    const form = usePurchaseListForm(ref(purchaseListDetail()))

    expect(form.addItem(option())).toBe(true)
    expect(form.addItem(option())).toBe(false)
    expect(form.pendingItemIds.value).toEqual([TINS_REF.id])

    const full = empty()
    for (let index = 0; index < 100; index += 1) {
      full.addItem(option({ item: { ...TINS_REF, id: `00000000-0000-4000-8000-${String(index).padStart(12, '0')}` } }))
    }
    expect(full.values.items).toHaveLength(100)
    expect(full.addItem(option())).toBe(false)
  })

  it('removeItem takes the item out and counts as a change', () => {
    const form = usePurchaseListForm(ref(purchaseListDetail()))
    form.removeItem(form.values.items[0]!.item.id)

    expect(form.values.items).toEqual([])
    expect(form.changeCount.value).toBe(1)
  })

  it('setFrequency clears the days outside weekly and the day of the month outside monthly; going back to the saved value zeroes the changes', () => {
    // case 16
    const form = usePurchaseListForm(ref(purchaseListDetail()))

    form.setFrequency('monthly')
    expect(form.values.weekdays).toEqual([])
    expect(form.changeCount.value).toBe(1)
    form.values.monthDay = 5
    form.setFrequency('weekly')
    expect(form.values.monthDay).toBeNull()
    form.values.weekdays = [1, 3, 6]

    expect(form.changeCount.value).toBe(0)
    expect(form.isDirty.value).toBe(false)
  })

  it('setStartsOn marks the date as changed only when it differs from the saved one', () => {
    const form = usePurchaseListForm(ref(purchaseListDetail()))

    form.setStartsOn('2026-12-28')
    expect(form.values.startsOnChanged).toBe(true)
    form.setStartsOn(null)
    expect(form.values.startsOnChanged).toBe(true)
    form.setStartsOn('2026-12-14')
    expect(form.values.startsOnChanged).toBe(false)
  })

  it('computes the preview from the values while editing', () => {
    const form = usePurchaseListForm(ref(purchaseListDetail()))
    expect(form.preview.value).toEqual(['2026-12-19', '2026-12-21'])

    form.setFrequency('daily')
    expect(form.preview.value).toEqual(['2026-12-19', '2026-12-20'])
  })

  it('reseed makes the new detail the baseline and leaves the form clean; discard goes back to it', () => {
    // case 17
    const form = usePurchaseListForm(ref(purchaseListDetail()))
    form.values.name = 'Mudei'
    expect(form.isDirty.value).toBe(true)

    form.reseed(purchaseListDetail({ name: 'Mudei', updated_at: '2026-12-19T15:00:00.000Z' }))
    expect(form.isDirty.value).toBe(false)
    expect(form.baseline.value.name).toBe('Mudei')

    form.values.name = 'Outra vez'
    form.discard()
    expect(form.values.name).toBe('Mudei')
  })

  it('follows a new detail under a clean form but not under a dirty one', async () => {
    const detail = ref<PurchaseListDetail | null>(purchaseListDetail())
    const form = usePurchaseListForm(detail)

    detail.value = purchaseListDetail({ name: 'Do servidor', updated_at: '2026-12-19T15:00:00.000Z' })
    await nextTick()
    expect(form.values.name).toBe('Do servidor')

    form.values.name = 'Digitado'
    detail.value = purchaseListDetail({ name: 'Outro do servidor', updated_at: '2026-12-19T16:00:00.000Z' })
    await nextTick()
    expect(form.values.name).toBe('Digitado')
  })

  it('on a new weekly list "Começa em" follows the chosen days, until the user types a date', () => {
    const form = empty()

    form.setWeekdays([1])
    expect(form.values.startsOn).toBe('2026-12-21') // the 19th is a Saturday
    form.setWeekdays([1, 6])
    expect(form.values.startsOn).toBe('2026-12-19')
    form.setWeekdays([])
    expect(form.values.startsOn).toBe('2026-12-19')

    form.setWeekdays([1])
    form.setStartsOn('2026-12-30')
    form.setWeekdays([2])
    expect(form.values.startsOn).toBe('2026-12-30')
  })

  it('goes back to today when the frequency leaves "Semanal", and does not follow in the edit form', () => {
    const form = empty()
    form.setWeekdays([1])
    form.setFrequency('daily')
    expect(form.values).toMatchObject({ frequency: 'daily', weekdays: [], startsOn: '2026-12-19' })

    const detail = purchaseListDetail()
    const edit = usePurchaseListForm(ref(detail))
    edit.setWeekdays([2])
    expect(edit.values.startsOn).toBe(detail.starts_on)
  })
})
