import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { postingDetail } from '../fixtures'
import { salesService } from '../service'
import ReversePostingDialog from './ReversePostingDialog.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

const TARGET = { id: postingDetail().id, code: 'VD-2026-007', period_start: '2026-11-03', period_end: '2026-11-09', items_count: 48 }

function mountDialog() {
  const open = ref(true)
  const events = { reversed: [] as unknown[], gone: [] as unknown[] }
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ReversePostingDialog, {
            posting: TARGET,
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            onReversed: (value: unknown) => events.reversed.push(value),
            onGone: (value: unknown) => events.gone.push(value),
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  return { open, events }
}

const dialog = () => document.querySelector('[role="dialog"]')!
const confirmButton = () => dialog().querySelector<HTMLButtonElement>('[data-part="confirm-reversal"]')!
async function typeReason(value: string) {
  const field = dialog().querySelector<HTMLInputElement>('input[name="reason"]')!
  field.value = value
  field.dispatchEvent(new Event('input'))
  await flushPromises()
}
const REASON = 'Arquivo do caixa de outra semana, enviado por engano'

describe('ReversePostingDialog', () => {
  it('asks only for the justification and sends { reason } (frame K04)', async () => {
    // Sales 21 · case 12
    const reverse = vi.spyOn(salesService, 'reversePosting').mockResolvedValue(postingDetail({ status: 'reversed' }))
    const { open, events } = mountDialog()
    await flushPromises()

    expect(dialog().textContent).toContain('Cancelar o lançamento VD-2026-007?')
    expect(dialog().textContent).toContain('Vendas de 03/11 a 09/11/2026 · 48 insumos')
    expect(dialog().textContent).toContain(
      'O estoque não muda. O lançamento sai da comparação das contagens, inclusive das já validadas, e fica no histórico como "Cancelado".',
    )
    expect(dialog().textContent).toContain('Obrigatória, de 10 a 400 caracteres.')
    expect(dialog().querySelector('input[type="password"]')).toBeNull()
    expect(confirmButton().textContent?.trim()).toBe('Cancelar lançamento')
    expect(confirmButton().disabled).toBe(true)

    await typeReason('curta')
    expect(dialog().textContent).toContain('Escreva ao menos 10 caracteres.')
    await typeReason(`  ${REASON}  `)
    confirmButton().click()
    await flushPromises()

    expect(reverse).toHaveBeenCalledWith(TARGET.id, { reason: REASON })
    expect(events.reversed).toHaveLength(1)
    expect(open.value).toBe(false)
  })

  it('says in the dialog that the posting was already cancelled', async () => {
    // Sales 21 · case 12
    vi.spyOn(salesService, 'reversePosting').mockRejectedValue(
      new ApiError(409, 'POSTING_ALREADY_REVERSED', 'Already reversed.'),
    )
    const { open } = mountDialog()
    await flushPromises()
    await typeReason(REASON)
    confirmButton().click()
    await flushPromises()

    expect(dialog().querySelector('[data-part="reverse-error"]')!.textContent).toContain('Este lançamento já foi cancelado.')
    expect(open.value).toBe(true)
  })

  it('shows the field error of a VALIDATION_ERROR and closes on a posting not found', async () => {
    // Sales 21 §7
    const reverse = vi
      .spyOn(salesService, 'reversePosting')
      .mockRejectedValueOnce(new ApiError(422, 'VALIDATION_ERROR', 'Invalid.', { reason: 'too short' }))
      .mockRejectedValueOnce(new ApiError(404, 'POSTING_NOT_FOUND', 'Not found.'))
    const { open, events } = mountDialog()
    await flushPromises()
    await typeReason(REASON)

    confirmButton().click()
    await flushPromises()
    expect(dialog().textContent).toContain('Escreva ao menos 10 caracteres.')

    await typeReason(`${REASON}.`)
    confirmButton().click()
    await flushPromises()
    expect(reverse).toHaveBeenCalledTimes(2)
    expect(events.gone).toEqual(['Lançamento não encontrado.'])
    expect(open.value).toBe(false)
  })
})
