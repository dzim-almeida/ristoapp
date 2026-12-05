import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { operatorsService } from '@/shared/api/operators'
import { BaseTooltipProvider } from '@/shared/components'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'

import { LOT_ID, ORDER_ID, labelInfo, labelUse, lotByCode } from '../label-reading.fixtures'
import type { LabelBatch, PrintLabels } from '../types'
import DeviceLabelReadingDialog from './DeviceLabelReadingDialog.vue'
import { deviceInventoryService } from './service'

vi.mock('@/shared/composables/useDeviceSound', () => ({ useDeviceSound: () => ({ play: vi.fn() }) }))

const MARCOS = '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const ANA = '1f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const PORTION_ID = '77777777-7777-4777-8777-000000000001'

const LOT_LABELS: PrintLabels = {
  lot_id: LOT_ID,
  code: 'OP-2026-084',
  item_name: 'Molho de Tomate Rústico',
  unit: 'kg',
  produced_at: '2026-12-03T11:32:00Z',
  expires_at: '2026-12-06T11:32:00Z',
  conservation_mode_name: 'Refrigerado',
  temperature_range: 'até 4 °C',
  responsible_name: 'Ana Souza',
  lot_quantity: '5.000',
  labels: [{ portion_id: PORTION_ID, portion_number: 11, label: 'Sobra da Porção 4', quantity: '0.200', printable: true }],
}

let wrapper: VueWrapper | undefined
let print: ReturnType<typeof vi.fn>

async function mountDialog(request: LabelReadingRequest | null = null, idleSeconds = 60) {
  const open = ref(true)
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(DeviceLabelReadingDialog, { open: open.value, 'onUpdate:open': (value: boolean) => (open.value = value), request, idleSeconds }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
  return open
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const text = () => dialog().textContent ?? ''
const buttons = () => [...dialog().querySelectorAll<HTMLButtonElement>('button')]
const button = (label: string) => buttons().find((node) => node.textContent?.trim() === label)
const part = (name: string) => dialog().querySelector<HTMLElement>(`[data-part="${name}"]`)
async function click(target: HTMLElement | undefined) {
  expect(target).toBeDefined()
  target!.click()
  await flushPromises()
}
async function typePin(pin: string) {
  for (const digit of pin) await click(buttons().find((node) => node.textContent?.trim() === digit && node.closest('[aria-label="Teclado numérico"]')))
}
async function choose(name: string) {
  await click(buttons().find((node) => node.closest('[aria-label="Quem está fazendo"]') && node.textContent?.includes(name)))
}

beforeEach(() => {
  vi.spyOn(operatorsService, 'listOperators').mockResolvedValue([
    { id: MARCOS, name: 'Marcos Silva' },
    { id: ANA, name: 'Ana Souza' },
  ])
  print = vi.fn()
  vi.stubGlobal('print', print)
})

afterEach(() => {
  window.dispatchEvent(new Event('afterprint'))
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('DeviceLabelReadingDialog (Operational 10 §11.2)', () => {
  it('goes from the list to the PIN and back, keeping the list', async () => {
    // case 14
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })

    expect(text()).toContain('Leia tudo o que vai usar ou devolver. O nome e o PIN vêm no fim.')
    expect(part('idle-seal')!.textContent).toContain('Fecha sozinho em 60 s')
    expect(part('step-count')!.textContent).toBe('Etapa 1 de 2')
    expect(text()).toContain('Lidas agora · 1')
    expect(text()).toContain('Nada sai do estoque até o PIN.')
    expect(text()).toContain('Um som para leitura e outro para recusa.')
    expect(part('continue')!.textContent?.trim()).toBe('Continuar · 1 etiqueta')

    await click(part('continue')!)
    expect(text()).toContain('Quem está confirmando?')
    expect(text()).toContain('1 etiqueta sai do estoque.')
    expect(text()).toContain('Ao completar o PIN, as leituras são gravadas.')
    expect(part('step-count')!.textContent).toBe('Etapa 2 de 2')

    await click(part('back')!)
    expect(text()).toContain('Lidas agora · 1')
    expect(dialog().querySelectorAll('[data-part="device-read-row"]')).toHaveLength(1)
  })

  it('marks who opened the order and says where the readings go', async () => {
    // case 19 (the description)
    await mountDialog({ order: { id: ORDER_ID, code: 'OP-2026-090', responsibleName: 'Ana Souza' } })
    expect(text()).toContain('As leituras entram na OP-2026-090.')
  })

  it('closes and drops the list after 60 s without use; a touch starts over', async () => {
    // case 15
    vi.useFakeTimers()
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const batch = vi.spyOn(deviceInventoryService, 'labelBatch')
    const open = await mountDialog({ lotId: LOT_ID, portionNumber: 4 })

    vi.advanceTimersByTime(50_000)
    await flushPromises()
    expect(part('idle-seal')!.textContent).toContain('Fecha sozinho em 10 s')
    part('device-label-reading')!.dispatchEvent(new Event('pointerdown'))
    await flushPromises()
    expect(part('idle-seal')!.textContent).toContain('Fecha sozinho em 60 s')

    vi.advanceTimersByTime(60_000)
    await flushPromises()
    expect(open.value).toBe(false)
    expect(batch).not.toHaveBeenCalled()
  })

  it('shows the label of the leftover and records its print in the name of the cook of the PIN', async () => {
    // case 16
    const use = labelUse()
    const batchResult: LabelBatch = {
      results: [
        { kind: 'use', use, corrected_lot: null, portion: null },
        {
          kind: 'leftover',
          use,
          corrected_lot: null,
          portion: { id: PORTION_ID, number: 11, kind: 'leftover', label: 'Sobra da Porção 4', quantity: '0.200', status: 'label_pending' },
        },
      ],
    }
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(deviceInventoryService, 'labelBatch').mockResolvedValue(batchResult)
    vi.spyOn(deviceInventoryService, 'lotLabels').mockResolvedValue(LOT_LABELS)
    const record = vi.spyOn(deviceInventoryService, 'recordLabelPrint').mockResolvedValue(LOT_LABELS)
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })

    await click(button('Sobra'))
    wrapper!.findComponent({ name: 'BaseDecimalInput' }).vm.$emit('update:modelValue', '0.200')
    await flushPromises()
    await click(button('Incluir a sobra de 0,2 kg'))
    await click(part('continue')!)
    expect(text()).toContain('1 etiqueta sai do estoque. Sobra de 0,2 kg para etiquetar.')
    await choose('Marcos Silva')
    await typePin('1234')

    expect(part('result-saved')!.textContent).toContain('Gravado no nome de Marcos Silva')
    expect(part('result-saved')!.textContent).toContain('1 etiqueta saiu do estoque. A sobra de 0,2 kg voltou ao lote.')
    expect(text()).toContain('Etiqueta da sobra')
    expect(text()).toContain('A sobra fica com "Etiqueta pendente" e não pode ser lida até a impressão ser confirmada.')
    expect(part('leftover-previews')!.querySelectorAll('[role="img"]').length).toBeGreaterThan(0)

    await click(part('print-leftover')!)
    expect(record).toHaveBeenCalledWith(LOT_ID, { portion_ids: [PORTION_ID], operator_id: MARCOS })
    expect(print).toHaveBeenCalled()
  })

  it('offers "Ler a etiqueta certa" after a return of a completed order and reads with corrects_use_id', async () => {
    // case 17
    const use = labelUse({ reference: { id: ORDER_ID, code: 'OP-2026-070' } })
    vi.spyOn(deviceInventoryService, 'getLabel')
      .mockResolvedValueOnce(labelInfo({ use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [use] }))
      .mockResolvedValueOnce(labelInfo({ portion_number: 6, portion_label: 'Porção 6 de 10' }))
    vi.spyOn(deviceInventoryService, 'labelBatch').mockResolvedValueOnce({
      results: [{ kind: 'return', use, corrected_lot: { ...use.lot, item_name: 'Lasanha' }, portion: null }],
    })
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })

    await click(button('Incluir a devolução'))
    await click(part('continue')!)
    await choose('Marcos Silva')
    await typePin('1234')
    expect(part('result-corrected')!.textContent).toContain('estava na OP-2026-070 (Lasanha), já concluída')

    await click(part('read-right-label')!)
    expect(text()).toContain('Leia a etiqueta usada de verdade na OP-2026-070.')
    expect(text()).toContain('Lidas agora · 0')
  })

  it('discards an expired lot with its own PIN, outside the list', async () => {
    // case 18
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo({ use_refusal: 'LABEL_LOT_EXPIRED', lot_status: 'expired', can_use: false }))
    const discard = vi.spyOn(deviceInventoryService, 'discardLot').mockResolvedValue()
    const batch = vi.spyOn(deviceInventoryService, 'labelBatch')
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })

    expect(part('reading-feedback')!.textContent).toContain('Lote vencido. Não pode ser usado.')
    await click(button('Descartar lote'))
    expect(part('discard-panel')).not.toBeNull()
    await click(part('discard-panel')!.querySelectorAll('button')[1] as HTMLElement)
    expect(text()).toContain('Quem está descartando?')
    expect(text()).toContain('Ao completar o PIN, o lote é descartado.')
    await choose('Ana Souza')
    await typePin('4321')

    expect(discard).toHaveBeenCalledWith(LOT_ID, { operator_id: ANA, pin: '4321' })
    expect(batch).not.toHaveBeenCalled()
    expect(part('reading-feedback')!.textContent).toContain('Lote OP-2026-084 descartado.')
  })

  it('marks the portion read now, says what to do in the typed mode and keeps the mode (F7)', async () => {
    vi.spyOn(deviceInventoryService, 'getLotByCode').mockResolvedValue(lotByCode())
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo({ portion_number: 2, portion_label: 'Porção 2 de 4', label_code: 'OP-2026-084-2' }))
    const open = await mountDialog()
    await click([...dialog().querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.includes('Digitar código')))
    // F7 (2026-12-04): the empty list speaks of the typed code, not of the camera
    expect(part('device-read-empty')!.textContent?.trim()).toBe('Digite o código da primeira etiqueta.')

    const lot = dialog().querySelector<HTMLInputElement>('input[placeholder="084"]')!
    lot.value = '084'
    lot.dispatchEvent(new Event('input'))
    await flushPromises()
    await click(button('Buscar'))
    await click([...dialog().querySelectorAll<HTMLElement>('[data-part="portion"]')].find((node) => node.textContent?.startsWith('2')))
    await click(buttons().find((node) => node.textContent?.trim().startsWith('Incluir a porção 2')))
    // The portion in the list is marked in the grid, and no longer chosen
    const second = [...dialog().querySelectorAll<HTMLElement>('[data-part="portion"]')].find((node) => node.textContent?.startsWith('2'))!
    expect(second.textContent).toContain('lida agora')
    expect(second.getAttribute('aria-checked')).toBe('false')

    open.value = false
    await flushPromises()
    open.value = true
    await flushPromises()
    // The dialog opens again in the last mode used
    expect(dialog().querySelector('input[placeholder="084"]')).not.toBeNull()
  })
})

