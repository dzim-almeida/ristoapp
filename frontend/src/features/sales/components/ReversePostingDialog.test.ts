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

function mountDialog() {
  const open = ref(true)
  const events = { reversed: [] as unknown[], gone: [] as unknown[] }
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ReversePostingDialog, {
            posting: postingDetail({ items: Array.from({ length: 48 }, (_, index) => ({ ...postingDetail().items[0]!, item_id: `00000000-0000-4000-8000-${String(index).padStart(12, '0')}` })) }),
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
async function type(selector: string, value: string) {
  const field = dialog().querySelector<HTMLInputElement | HTMLTextAreaElement>(selector)!
  field.value = value
  field.dispatchEvent(new Event('input'))
  await flushPromises()
}
const REASON = 'Arquivo do período errado: o caixa gerou o relatório de 10 a 16/11.'

describe('ReversePostingDialog', () => {
  it('summarizes the posting and confirms only with a valid justification and password', async () => {
    // Sales 15 · case 11
    mountDialog()
    await flushPromises()

    expect(dialog().querySelector('[data-part="summary"]')!.textContent).toBe('48 insumos · 3 divergências pendentes')
    expect(dialog().querySelector('[data-part="effect"]')!.textContent).toBe(
      'O estoque dos 48 insumos volta ao que era antes deste lançamento e o custo médio é refeito. As 3 divergências pendentes serão encerradas.',
    )
    expect(dialog().textContent).toContain('R$ 18.432,50')
    expect(confirmButton().disabled).toBe(true)

    await type('textarea', 'curta')
    expect(dialog().textContent).toContain('A justificativa deve ter pelo menos 10 caracteres.')
    await type('textarea', REASON)
    expect(confirmButton().disabled).toBe(true)
    await type('input[type="password"]', 'segredo')
    expect(confirmButton().disabled).toBe(false)
  })

  it('keeps the justification and clears the password after a wrong one; closes when already reversed', async () => {
    // Sales 15 · case 11
    vi.spyOn(salesService, 'reversePosting').mockRejectedValueOnce(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }))
    const { open, events } = mountDialog()
    await flushPromises()
    await type('textarea', REASON)
    await type('input[type="password"]', 'errada')

    confirmButton().click()
    await flushPromises()

    expect(salesService.reversePosting).toHaveBeenCalledWith(postingDetail().id, { reason: REASON, password: 'errada' })
    expect(dialog().textContent).toContain('Senha incorreta.')
    expect(dialog().querySelector<HTMLTextAreaElement>('textarea')!.value).toBe(REASON)
    expect(dialog().querySelector<HTMLInputElement>('input[type="password"]')!.value).toBe('')
    expect(open.value).toBe(true)

    vi.mocked(salesService.reversePosting).mockRejectedValueOnce(new ApiError(409, 'POSTING_ALREADY_REVERSED', 'Este lançamento já foi estornado.'))
    await type('input[type="password"]', 'certa')
    confirmButton().click()
    await flushPromises()

    expect(events.gone).toEqual(['Este lançamento já foi estornado.'])
    expect(open.value).toBe(false)
  })
})
