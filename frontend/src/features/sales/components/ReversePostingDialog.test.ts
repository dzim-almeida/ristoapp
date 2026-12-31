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
  const field = dialog().querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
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
      'O estoque não muda. O lançamento sai do faturamento e do consumo esperado, e fica no histórico como “Cancelado”.',
    )
    expect(dialog().textContent).toContain('De 10 a 400 caracteres.')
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

  it('takes 10 to 400 characters in a textarea with a counter', async () => {
    // Sales 42 · case 07
    mountDialog()
    await flushPromises()
    const field = dialog().querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    expect(field.rows).toBe(3)
    expect(field.maxLength).toBe(400)

    await typeReason('a'.repeat(9))
    expect(confirmButton().disabled).toBe(true)
    expect(dialog().textContent).toContain('9/400')
    await typeReason('a'.repeat(10))
    expect(confirmButton().disabled).toBe(false)
    await typeReason('a'.repeat(400))
    expect(confirmButton().disabled).toBe(false)
    expect(dialog().textContent).toContain('400/400')
    await typeReason('a'.repeat(401))
    expect(confirmButton().disabled).toBe(true)
    expect(dialog().textContent).toContain('A justificativa pode ter no máximo 400 caracteres.')
  })
})
