import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseDateRangePicker, BaseTooltipProvider } from '@/shared/components'

import { closedDay } from '../fixtures'
import { salesService } from '../service'
import ClosedDaysDialog from './ClosedDaysDialog.vue'

let wrapper: VueWrapper | undefined
let queryClient: QueryClient

async function mountDialog(props: Record<string, unknown> = {}) {
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ClosedDaysDialog, { open: true, ...props })) },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return wrapper
}

const body = () => document.body.textContent ?? ''
const buttons = () => [...document.querySelectorAll('button')]
const button = (name: string) => buttons().find((node) => (node.getAttribute('aria-label') ?? node.textContent?.trim()) === name)!

async function choose(start: string, end: string = start) {
  wrapper!.findComponent(BaseDateRangePicker).vm.$emit('update:modelValue', { start, end })
  await flushPromises()
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-11-18T15:00:00-03:00'))
  vi.spyOn(salesService, 'listClosedDays').mockResolvedValue([closedDay({ day: '2026-11-03' }), closedDay()])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('ClosedDaysDialog', () => {
  it('lists the marked days of the last year, the newest first', async () => {
    // Sales 29 · case 15
    await mountDialog()

    expect(salesService.listClosedDays).toHaveBeenCalledWith('2025-11-18', '2026-11-18')
    const rows = [...document.querySelectorAll('li')].map((row) => row.textContent)
    expect(rows[0]).toContain('Ter 10/11/2026')
    expect(rows[0]).toContain('Marcado por Rafael Souza')
    expect(rows[1]).toContain('Ter 03/11/2026')
    expect(wrapper!.findComponent(BaseDateRangePicker).props('max')).toBe('2026-11-18')
  })

  it('says there is no marked day, and offers to read again after a failure', async () => {
    vi.mocked(salesService.listClosedDays).mockResolvedValue([])
    await mountDialog()
    expect(body()).toContain('Nenhum dia marcado nos últimos 12 meses.')
    wrapper!.unmount()
    document.body.innerHTML = ''

    vi.mocked(salesService.listClosedDays).mockRejectedValueOnce(new ApiError(503, 'SERVICE_UNAVAILABLE', 'x')).mockResolvedValue([closedDay()])
    await mountDialog()
    expect(body()).toContain('Não foi possível carregar os dias sem vendas.')
    button('Tentar novamente').click()
    await flushPromises()
    expect(body()).toContain('Ter 10/11/2026')
  })

  it.each([
    ['one day', '2026-11-12', '2026-11-12'],
    ['a period', '2026-11-12', '2026-11-14'],
  ])('marks %s and reads the sales and the counts again', async (_label, start, end) => {
    // Sales 29 · cases 15 and 18
    const mark = vi.spyOn(salesService, 'markClosedDays').mockResolvedValue([closedDay({ day: start })])
    await mountDialog()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
    expect(button('Marcar').hasAttribute('disabled')).toBe(true)

    await choose(start, end)
    button('Marcar').click()
    await flushPromises()

    expect(mark).toHaveBeenCalledWith(start, end)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
    expect(wrapper!.findComponent(BaseDateRangePicker).props('modelValue')).toEqual({ start: null, end: null })
  })

  it('unmarks a day', async () => {
    const unmark = vi.spyOn(salesService, 'unmarkClosedDay').mockResolvedValue()
    await mountDialog()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    button('Desmarcar 10/11/2026').click()
    await flushPromises()

    expect(unmark).toHaveBeenCalledWith('2026-11-10')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })

  it.each(['DAY_HAS_SALES', 'CLOSED_DAYS_INVALID'])('shows the message of %s at the field', async (code) => {
    // Sales 29 · case 16
    vi.spyOn(salesService, 'markClosedDays').mockRejectedValue(new ApiError(409, code, 'Já há venda lançada em parte desses dias (VD-2026-007).'))
    await mountDialog()

    await choose('2026-11-10')
    button('Marcar').click()
    await flushPromises()

    expect(document.querySelector('[data-part="error"]')!.textContent).toContain('VD-2026-007')
    expect(document.querySelector('[data-part="save-error"]')).toBeNull()
  })

  it('reads the list again without an error for a day already unmarked, and says the rest', async () => {
    // Sales 29 · case 16
    const unmark = vi.spyOn(salesService, 'unmarkClosedDay').mockRejectedValueOnce(new ApiError(404, 'CLOSED_DAY_NOT_FOUND', 'x'))
    await mountDialog()

    button('Desmarcar 10/11/2026').click()
    await flushPromises()
    expect(salesService.listClosedDays).toHaveBeenCalledTimes(2)
    expect(document.querySelector('[data-part="save-error"]')).toBeNull()

    unmark.mockRejectedValueOnce(new ApiError(503, 'SERVICE_UNAVAILABLE', 'x'))
    button('Desmarcar 10/11/2026').click()
    await flushPromises()
    expect(document.querySelector('[data-part="save-error"]')!.textContent).toContain('Não foi possível salvar. Tente de novo.')
  })

  it('opens with the range asked for, ready to mark', async () => {
    // Sales 41 · case 11
    await mountDialog({ initialRange: { start: '2026-11-10', end: '2026-11-12' } })

    expect(wrapper!.findComponent(BaseDateRangePicker).props('modelValue')).toEqual({ start: '2026-11-10', end: '2026-11-12' })
    expect(button('Marcar').hasAttribute('disabled')).toBe(false)
    expect(body()).toContain('Eles contam como lançados, com faturamento zero.')
    expect(body()).not.toContain('CMV')
    expect(document.querySelector('[data-part="limit"]')).toBeNull()
  })

  it('takes the first 31 days of a longer range and says the limit', async () => {
    // Sales 41 · case 11
    await mountDialog({ initialRange: { start: '2026-09-01', end: '2026-10-10' } })

    expect(wrapper!.findComponent(BaseDateRangePicker).props('modelValue')).toEqual({ start: '2026-09-01', end: '2026-10-01' })
    expect(document.querySelector('[data-part="limit"]')!.textContent).toContain('Marque no máximo 31 dias por vez.')
  })

  it('says what was marked, so the page that asked for it can go on', async () => {
    vi.spyOn(salesService, 'markClosedDays').mockResolvedValue([])
    const onMarked = vi.fn()
    await mountDialog({ initialRange: { start: '2026-11-10', end: '2026-11-12' }, onMarked })
    document.querySelector<HTMLFormElement>('[role="dialog"] form')!.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }))
    await flushPromises()

    expect(onMarked).toHaveBeenCalledWith({ start: '2026-11-10', end: '2026-11-12' })
  })
})
