import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { OUTGOING, movement, movementItem, reversalPreview } from '../fixtures'
import { movementsService } from '../service'
import type { Movement, ReversalPreview } from '../types'
import ReversalDialog from './ReversalDialog.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function openDialog(value: Movement, stock: string, preview: ReversalPreview | Error = reversalPreview({ cost_adjusted: false })) {
  const read = vi.spyOn(movementsService, 'getReversalPreview')
  if (preview instanceof Error) read.mockRejectedValue(preview)
  else read.mockResolvedValue(preview)
  vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem({ stock }))
  const open = ref(true)
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ReversalDialog, { open: open.value, movement: value, 'onUpdate:open': (next: boolean) => (open.value = next) }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return { open, dialog: () => document.querySelector<HTMLElement>('[role="dialog"]') }
}

const button = (label: string) =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === label)!

describe('ReversalDialog', () => {
  it('sums up the line and the effect on the balance', async () => {
    // Transactions 07 · case 05
    const { dialog } = await openDialog(OUTGOING, '35.500')

    const original = dialog()!.querySelector('[data-part="original"]')!.textContent!
    expect(original).toContain('MV-7A1B2C3D')
    expect(original).toContain('Filé mignon')
    expect(original).toContain('Saída')
    expect(original).toContain('-10 kg')
    expect(dialog()!.querySelector('[data-part="effect"]')!.textContent?.trim()).toBe(
      'O saldo de Filé mignon passa de 35,5 kg para 45,5 kg.',
    )
  })

  it('warns when the balance does not cover the reversal and blocks the confirmation', async () => {
    // Transactions 07 · case 06
    const purchase = movement({ quantity: '10.000', stock_quantity: '10.000', total_value: '1000.00' })
    const { dialog } = await openDialog(purchase, '5.500')

    expect(dialog()!.querySelector('[data-part="effect"]')!.textContent?.trim()).toBe(
      'O saldo atual (5,5 kg) não cobre este estorno. Corrija com um ajuste.',
    )
    expect(button('Confirmar estorno').disabled).toBe(true)
  })

  it('shows both field errors and sends nothing', async () => {
    // Transactions 07 · case 07
    const reverse = vi.spyOn(movementsService, 'reverseMovement')
    const { dialog } = await openDialog(OUTGOING, '35.500')

    button('Confirmar estorno').click()
    await flushPromises()

    expect(dialog()!.textContent).toContain('A justificativa precisa de pelo menos 10 caracteres.')
    expect(dialog()!.textContent).toContain('Informe sua senha.')
    expect(reverse).not.toHaveBeenCalled()
  })

  it('opens empty again after closing', async () => {
    // Transactions 07 · case 08
    const { open, dialog } = await openDialog(OUTGOING, '35.500')
    const reason = dialog()!.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Saída lançada em duplicidade.'
    reason.dispatchEvent(new Event('input'))
    const password = dialog()!.querySelector<HTMLInputElement>('input[name="password"]')!
    password.value = 'Senha@2026'
    password.dispatchEvent(new Event('input'))
    await flushPromises()

    open.value = false
    await flushPromises()
    open.value = true
    await flushPromises()

    expect(dialog()!.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!.value).toBe('')
    expect(dialog()!.querySelector<HTMLInputElement>('input[name="password"]')!.value).toBe('')
  })

  it('clears a wrong password, focuses it and keeps the justification', async () => {
    // Transactions 07 · case 10
    vi.spyOn(movementsService, 'reverseMovement').mockRejectedValue(
      new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }),
    )
    const { open, dialog } = await openDialog(OUTGOING, '35.500')
    const reason = dialog()!.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Saída lançada em duplicidade.'
    reason.dispatchEvent(new Event('input'))
    const password = dialog()!.querySelector<HTMLInputElement>('input[name="password"]')!
    password.value = 'Errada@2026'
    password.dispatchEvent(new Event('input'))
    await flushPromises()

    button('Confirmar estorno').click()
    await flushPromises()

    expect(open.value).toBe(true)
    expect(dialog()!.textContent).toContain('Senha incorreta.')
    const field = dialog()!.querySelector<HTMLInputElement>('input[name="password"]')!
    expect(field.value).toBe('')
    expect(document.activeElement).toBe(field)
    expect(dialog()!.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!.value).toBe('Saída lançada em duplicidade.')
  })

  it('keeps a production line from being confirmed again', async () => {
    // Transactions 12 · case 12: the line opened before the list knew it came from an order
    const message = 'Lançamentos de ordens de produção não podem ser estornados. Corrija o saldo com um Ajuste.'
    vi.spyOn(movementsService, 'reverseMovement').mockRejectedValue(new ApiError(409, 'PRODUCTION_MOVEMENT_NOT_REVERSIBLE', message))
    const { dialog } = await openDialog(OUTGOING, '35.500')
    const reason = dialog()!.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Saída lançada em duplicidade.'
    reason.dispatchEvent(new Event('input'))
    const password = dialog()!.querySelector<HTMLInputElement>('input[name="password"]')!
    password.value = 'Senha@2026'
    password.dispatchEvent(new Event('input'))
    await flushPromises()

    button('Confirmar estorno').click()
    await flushPromises()

    expect(dialog()!.textContent).toContain(message)
    expect(button('Confirmar estorno').disabled).toBe(true)
  })

  it('takes the effect from the quantity in the stock unit, packages included (Transactions 09)', async () => {
    // Transactions 09 · case 13
    const byPackage = movement({ quantity: '2.000', quantity_unit: 'Caixa 12 kg', stock_quantity: '24.000', total_value: '2160.00' })
    const first = await openDialog(byPackage, '69.500')
    expect(first.dialog()!.textContent).toContain('O saldo de Filé mignon passa de 69,5 kg para 45,5 kg.')
    wrapper?.unmount()
    document.body.innerHTML = ''

    const grams = movement({
      movement_type: 'production_use',
      quantity: '-500.000',
      quantity_unit: 'g',
      stock_quantity: '-0.500',
      total_value: '-44.95',
    })
    const second = await openDialog(grams, '45.000')
    expect(second.dialog()!.textContent).toContain('O saldo de Filé mignon passa de 45 kg para 45,5 kg.')
  })

  describe('after a cost adjustment (Transactions 26)', () => {
    const purchase = movement({ quantity: '10.000', stock_quantity: '10.000', total_value: '700.00' })
    const warning = () => document.querySelector<HTMLElement>('[data-part="corrected-cost"]')
    const type = (selector: string, value: string) => {
      const field = document.querySelector<HTMLInputElement>(selector)!
      field.value = value
      field.dispatchEvent(new Event('input'))
    }

    it('says the corrected cost stays and what the stock is worth', async () => {
      // case 2
      await openDialog(purchase, '20.000', reversalPreview())

      expect(movementsService.getReversalPreview).toHaveBeenCalledWith(purchase.id)
      expect(warning()?.textContent?.replace(/\s+/g, ' ').trim()).toBe(
        'O custo médio foi corrigido depois deste lançamento. O estorno devolve a quantidade e mantém o custo corrigido: ' +
          'R$ 45,00 / kg. O estoque passa a valer R$ 450,00.',
      )
    })

    it('stays quiet without an adjustment after the line', async () => {
      // case 3
      await openDialog(purchase, '20.000')
      expect(warning()).toBeNull()
    })

    it('says when no cost is left', async () => {
      // case 4
      await openDialog(purchase, '10.000', reversalPreview({ stock_after: '0.000', average_cost_after: null, stock_value_after: '0.00' }))
      expect(warning()?.textContent).toContain('O estorno devolve a quantidade e o estoque fica sem custo.')
    })

    it('neither warns nor blocks when the preview fails, and does not read it again after the reversal', async () => {
      // case 5
      const reverse = vi.spyOn(movementsService, 'reverseMovement').mockResolvedValue(movement({ movement_type: 'reversal' }))
      const { open } = await openDialog(purchase, '20.000', new ApiError(500, 'INTERNAL_ERROR', 'boom'))
      expect(warning()).toBeNull()

      type('textarea[name="reason"]', 'Lançado em duplicidade')
      type('input[name="password"]', 'Senha@2026')
      await flushPromises()
      button('Confirmar estorno').click()
      await flushPromises()

      expect(reverse).toHaveBeenCalledOnce()
      expect(open.value).toBe(false)
      expect(movementsService.getReversalPreview).toHaveBeenCalledOnce()
    })

    it('reads nothing while closed, and again on every opening', async () => {
      // case 6
      const { open } = await openDialog(purchase, '20.000', reversalPreview())
      open.value = false
      await flushPromises()
      expect(movementsService.getReversalPreview).toHaveBeenCalledOnce()

      open.value = true
      await flushPromises()
      expect(movementsService.getReversalPreview).toHaveBeenCalledTimes(2)
    })
  })
})
