import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { shortfall, shortfallPosting } from '../fixtures'
import { salesService } from '../service'
import type { Shortfall } from '../types'
import ResolveShortfallDialog from './ResolveShortfallDialog.vue'

let wrapper: VueWrapper | undefined
let queryClient: QueryClient

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

function mountDialog(row: Shortfall) {
  const open = ref(true)
  const events = { resolved: [] as unknown[], gone: [] as unknown[] }
  queryClient = new QueryClient()
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ResolveShortfallDialog, {
            shortfall: row,
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            onResolved: (value: unknown) => events.resolved.push(value),
            onGone: (value: unknown) => events.gone.push(value),
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { open, events }
}

const dialog = () => document.querySelector('[role="dialog"]')!
const press = (text: string) => [...dialog().querySelectorAll('button')].find((node) => node.textContent?.trim() === text)!.click()

describe('ResolveShortfallDialog', () => {
  it('shows what goes out, the cost and the balance after; resolves and closes', async () => {
    // Sales 15 · case 10
    const resolution = { item_id: shortfall().item_id, name: 'Frango (peito)', unit: 'kg' as const, resolved: '2.300', total_value: '71.76', still_pending: '0.000', postings: [] }
    vi.spyOn(salesService, 'resolveShortfall').mockResolvedValue(resolution)
    const { open, events } = mountDialog(shortfall())
    await flushPromises()

    expect(dialog().querySelector('[data-part="item"]')!.textContent).toContain('Pendente: 2,3 kg')
    expect(dialog().querySelector('[data-part="item"]')!.textContent).toContain('Saldo atual: 10 kg')
    expect([...dialog().querySelectorAll('[data-part="share"] td')].map((cell) => cell.textContent?.trim())).toEqual(['VD-2026-007', '03/11 a 09/11/2026', '2,3 kg'])
    expect(dialog().querySelector('[data-part="cost"]')!.textContent?.trim()).toBe(
      'Custo médio de hoje: R$ 31,20 / kg. Custo da baixa: R$ 71,76. O saldo de Frango (peito) passa de 10 kg para 7,7 kg.',
    )
    expect(dialog().querySelector('[data-part="reversal-note"]')!.textContent).toContain(
      'Esta baixa passa a fazer parte do lançamento VD-2026-007: se o lançamento for estornado, ela também é desfeita.',
    )
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    press('Resolver divergência')
    await flushPromises()

    expect(salesService.resolveShortfall).toHaveBeenCalledWith(shortfall().item_id)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
    expect(events.resolved).toEqual([resolution])
    expect(open.value).toBe(false)
  })

  it('explains a partial write-off over two postings', async () => {
    // Sales 15 · case 10
    mountDialog(
      shortfall({
        pending: '3.500',
        coverable: '2.000',
        balance: '2.000',
        postings: [shortfallPosting({ code: 'VD-2026-004', pending: '1.500' }), shortfallPosting({ code: 'VD-2026-007', pending: '2.000' })],
      }),
    )
    await flushPromises()

    expect([...dialog().querySelectorAll('[data-part="share"]')].map((row) => row.textContent)).toEqual([
      expect.stringContaining('1,5 kg'),
      expect.stringContaining('0,5 kg'),
    ])
    expect(dialog().querySelector('[data-part="cost"]')!.textContent).toContain('Cobre 2 kg dos 3,5 kg. Fica pendente: 1,5 kg.')
    expect(dialog().querySelector('[data-part="reversal-note"]')!.textContent).toContain(
      'Estas baixas passam a fazer parte dos lançamentos VD-2026-004 e VD-2026-007: se algum deles for estornado, a baixa dele também é desfeita.',
    )
  })

  it('keeps the dialog open when the balance no longer covers it, and reloads the list', async () => {
    // Sales 15 · case 10
    const message = 'O estoque guardado e válido ainda não cobre esta divergência. Registre uma Entrada ou um Ajuste e tente de novo.'
    vi.spyOn(salesService, 'resolveShortfall').mockRejectedValue(new ApiError(409, 'SHORTFALL_NOT_COVERED', message))
    const { open } = mountDialog(shortfall())
    await flushPromises()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    press('Resolver divergência')
    await flushPromises()

    expect(dialog().querySelector('[data-part="resolve-error"]')!.textContent).toContain(message)
    expect(open.value).toBe(true)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
  })
})
