import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { operatorsService } from '@/shared/api/operators'
import { BaseChipGroup, BaseDecimalInput, BaseTextarea, BaseTooltipProvider } from '@/shared/components'

import DeviceLossDialog from './DeviceLossDialog.vue'
import { deviceInventoryService } from './service'

const ITEM_ID = '3c5d7e9f-1a2b-4c3d-8e9f-0a1b2c3d4e5f'
const MARCOS = '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const ITEM = { id: ITEM_ID, name: 'Filé mignon', unit: 'kg' as const }
const JUSTIFICATION = 'Caiu no piso da cozinha e ficou impróprio.'

let wrapper: VueWrapper | undefined

async function mountDialog() {
  const open = ref(true)
  const saved = vi.fn()
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(DeviceLossDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            item: ITEM,
            onSaved: saved,
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return { open, saved }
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
async function fillData(quantity: string, justification: string) {
  wrapper!.findComponent(BaseDecimalInput).vm.$emit('update:modelValue', quantity)
  wrapper!.findComponent(BaseChipGroup).vm.$emit('update:modelValue', ['spoiled'])
  wrapper!.findComponent(BaseTextarea).vm.$emit('update:modelValue', justification)
  await flushPromises()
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

describe('DeviceLossDialog (Operational 13 §10.2)', () => {
  // case 03
  it('declares with the data, the confirmation and then the PIN, without correcting or cancelling', async () => {
    const declare = vi.spyOn(deviceInventoryService, 'declareLoss').mockResolvedValue()
    const { open, saved } = await mountDialog()
    expect(text()).toContain('Declarar perda')
    expect(part('cancel-loss')).toBeUndefined()

    await click(part('loss-continue'))
    expect(text()).toContain('Informe a quantidade perdida.')

    await fillData('1.500', JUSTIFICATION)
    await click(part('loss-continue'))
    expect(text()).toContain('Confirmar perda de 1,5 kg de Filé mignon?')

    await click(part('loss-confirm'))
    expect(text()).toContain('Quem está declarando?')
    await identify('Marcos Silva', '1234')

    expect(declare).toHaveBeenCalledWith(
      { item_id: ITEM_ID, quantity: '1.500', unit: 'kg', cause: 'spoiled', justification: JUSTIFICATION },
      { operator_id: MARCOS, pin: '1234' },
    )
    expect(saved).toHaveBeenCalled()
    expect(open.value).toBe(false)
  })

  // case 04
  it('shows the field error for a justification under 10 characters, without calling the service', async () => {
    const declare = vi.spyOn(deviceInventoryService, 'declareLoss').mockResolvedValue()
    await mountDialog()
    await fillData('1.500', 'curta')

    await click(part('loss-continue'))
    expect(text()).toContain('Escreva pelo menos 10 caracteres para justificar a perda.')
    expect(text()).not.toContain('Confirmar perda de')
    expect(declare).not.toHaveBeenCalled()
  })

  // case 05
  it('shows the server message of LOSS_EXCEEDS_STOCK, without a number of our own', async () => {
    vi.spyOn(deviceInventoryService, 'declareLoss').mockRejectedValue(new ApiError(422, 'LOSS_EXCEEDS_STOCK', 'A perda passa do estoque disponível.'))
    await mountDialog()
    await fillData('1.500', JUSTIFICATION)
    await click(part('loss-continue'))
    await click(part('loss-confirm'))
    await identify('Marcos Silva', '1234')

    expect(part('loss-alert')!.textContent).toContain('A perda passa do estoque disponível.')
    expect(part('loss-alert')!.textContent).not.toMatch(/\d/)
  })

  // case 06
  it('shows the text of PIN_NOT_SET from §11 and keeps the step', async () => {
    vi.spyOn(deviceInventoryService, 'declareLoss').mockRejectedValue(new ApiError(403, 'PIN_NOT_SET', 'Server text.'))
    await mountDialog()
    await fillData('1.500', JUSTIFICATION)
    await click(part('loss-continue'))
    await click(part('loss-confirm'))
    await identify('Marcos Silva', '1234')

    expect(part('loss-alert')!.textContent).toContain('Você ainda não criou seu PIN. Crie em Minha conta, no app.')
    expect(text()).toContain('Quem está declarando?')
  })
})
