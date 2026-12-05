import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { operatorsService } from '@/shared/api/operators'
import { BaseChipGroup, BaseDecimalInput, BaseTooltipProvider } from '@/shared/components'
import type { DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'

import { ITEM_ID } from '../fixtures'
import DeviceDeclaredLossDialog from './DeviceDeclaredLossDialog.vue'
import { deviceMovementsService } from './service'

const MARCOS = '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const LOSS_ID = '2f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const SAVED = { id: LOSS_ID, item: { id: ITEM_ID, name: 'Filé mignon', unit: 'kg' as const }, quantity: '1.500', unit: 'kg' as const }
const EDIT: DeclaredLossRequest = {
  mode: 'edit',
  loss: {
    id: LOSS_ID,
    item: { id: ITEM_ID, name: 'Filé mignon', unit: 'kg' },
    quantity: '1.500',
    unit: 'kg',
    cause: 'spoiled',
    occurredAt: '2026-12-04T10:00:00-03:00',
    actorName: 'Marcos Silva',
    createdAt: '2026-12-04T10:05:00-03:00',
    countCode: null,
  },
}

let wrapper: VueWrapper | undefined

async function mountDialog(request: DeclaredLossRequest, startWithCancel = false) {
  const open = ref(true)
  const saved = vi.fn()
  const cancelled = vi.fn()
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(DeviceDeclaredLossDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            request,
            startWithCancel,
            onSaved: saved,
            onCancelled: cancelled,
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return { open, saved, cancelled }
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const text = () => dialog().textContent ?? ''
const buttons = () => [...dialog().querySelectorAll<HTMLButtonElement>('button')]
async function click(target: HTMLElement | undefined) {
  expect(target).toBeDefined()
  target!.click()
  await flushPromises()
}
const part = (name: string) => document.querySelector<HTMLElement>(`[data-part="${name}"]`) ?? undefined
async function identify(name: string, pin: string) {
  await click(buttons().find((node) => node.closest('[aria-label="Quem está fazendo"]') && node.textContent?.includes(name)))
  for (const digit of pin) await click(buttons().find((node) => node.textContent?.trim() === digit && node.closest('[aria-label="Teclado numérico"]')))
}

beforeEach(() => {
  vi.spyOn(operatorsService, 'listOperators').mockResolvedValue([{ id: MARCOS, name: 'Marcos Silva' }])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('DeviceDeclaredLossDialog (Operational 10 §11.6)', () => {
  it('declares with the data, then the PIN', async () => {
    // case 20
    const declare = vi.spyOn(deviceMovementsService, 'declareLoss').mockResolvedValue(SAVED)
    const { open, saved } = await mountDialog({ mode: 'declare', item: { id: ITEM_ID, name: 'Filé mignon', unit: 'kg' } })

    expect(text()).toContain('A perda só explica a diferença. Ela não tira nada do estoque: quem baixa é a contagem.')
    await click(part('loss-continue'))
    expect(text()).toContain('Informe a quantidade perdida.')

    wrapper!.findComponent(BaseDecimalInput).vm.$emit('update:modelValue', '1.5')
    wrapper!.findComponent(BaseChipGroup).vm.$emit('update:modelValue', ['spoiled'])
    await flushPromises()
    await click(part('loss-continue'))
    expect(text()).toContain('Quem está declarando?')
    expect(text()).toContain('1,5 kg de Filé mignon · Estragou')
    expect(text()).toContain('Ao completar o PIN, a perda é declarada.')

    await identify('Marcos Silva', '1234')

    expect(declare).toHaveBeenCalledWith(expect.objectContaining({ item_id: ITEM_ID, quantity: '1.500', unit: 'kg', cause: 'spoiled' }), {
      operator_id: MARCOS,
      pin: '1234',
    })
    expect(saved).toHaveBeenCalledWith(SAVED, 'declare')
    expect(open.value).toBe(false)
  })

  it('corrects the own loss, and refuses another cook\'s with the text of §9', async () => {
    // case 21
    const update = vi
      .spyOn(deviceMovementsService, 'updateLoss')
      .mockRejectedValueOnce(new ApiError(403, 'DECLARED_LOSS_NOT_YOURS', 'Not yours.'))
      .mockResolvedValueOnce(SAVED)
    const { saved } = await mountDialog(EDIT)
    expect(text()).toContain('Corrigir perda declarada')
    expect(text()).toContain('Pode ser corrigida até a próxima contagem ser validada.')

    await click(part('loss-continue'))
    await identify('Marcos Silva', '1234')
    expect(part('loss-alert')!.textContent).toContain('Só quem declarou pode corrigir ou cancelar esta perda.')
    expect(saved).not.toHaveBeenCalled()

    await identify('Marcos Silva', '1234')
    expect(update).toHaveBeenLastCalledWith(LOSS_ID, expect.objectContaining({ quantity: '1.500', cause: 'spoiled' }), { operator_id: MARCOS, pin: '1234' })
    expect(saved).toHaveBeenCalledWith(SAVED, 'edit')
  })

  it('says when the loss already entered a validated count', async () => {
    vi.spyOn(deviceMovementsService, 'updateLoss').mockRejectedValue(new ApiError(409, 'DECLARED_LOSS_CLOSED', 'Closed.'))
    await mountDialog(EDIT)
    await click(part('loss-continue'))
    await identify('Marcos Silva', '1234')
    expect(part('loss-alert')!.textContent).toContain('Esta perda já entrou numa contagem validada e não pode mais mudar.')
  })

  it('cancels the declaration with the PIN', async () => {
    // case 22
    const cancel = vi.spyOn(deviceMovementsService, 'cancelLoss').mockResolvedValue()
    const { cancelled } = await mountDialog(EDIT)

    await click(part('cancel-loss'))
    expect(text()).toContain('Quem está cancelando?')
    expect(text()).toContain('Ao completar o PIN, a declaração é cancelada.')
    await identify('Marcos Silva', '1234')

    expect(cancel).toHaveBeenCalledWith(LOSS_ID, { operator_id: MARCOS, pin: '1234' })
    expect(cancelled).toHaveBeenCalled()
  })

  it('opens straight on the PIN of the cancel from the Movimentações menu', async () => {
    await mountDialog(EDIT, true)
    expect(text()).toContain('Quem está cancelando?')
  })
})
