import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'

import { LOT_ID, ORDER_ID, labelInfo, labelUse, lotByCode, wholeInfo } from '../label-reading.fixtures'
import { inventoryService } from '../service'
import LabelReadingDialog from './LabelReadingDialog.vue'

let wrapper: VueWrapper | undefined

async function mountDialog(request: LabelReadingRequest | null = null) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } },
    ],
  })
  await router.push('/')
  const open = ref(true)
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(LabelReadingDialog, { open: open.value, 'onUpdate:open': (value: boolean) => (open.value = value), request }),
        ),
    },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
  return open
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const text = () => dialog().textContent ?? ''
const buttons = () => [...dialog().querySelectorAll<HTMLButtonElement>('button')]
const click = async (label: string) => {
  buttons().find((node) => node.textContent?.trim() === label)!.click()
  await flushPromises()
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('LabelReadingDialog (Inventory 32 · cases 26 to 29)', () => {
  it('opens with the title, the description and both tabs; "Concluir" only with readings', async () => {
    // Case 26
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValueOnce(labelUse()).mockResolvedValueOnce(labelUse({ portion_number: 5, portion_label: 'Porção 5 de 10' }))
    await mountDialog()

    expect(text()).toContain('Ler etiqueta')
    expect(text()).toContain('As leituras ficam no seu nome.')
    expect(text()).toContain('Ler QR Code')
    expect(text()).toContain('Digitar código')
    expect(buttons().some((node) => node.textContent?.startsWith('Concluir'))).toBe(false)
    wrapper!.unmount()

    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })
    expect(buttons().find((node) => node.textContent?.startsWith('Concluir'))!.textContent?.trim()).toBe('Concluir · 1 etiqueta lida')
    expect(text()).toContain('Lidas agora · 1')
    expect(text()).toContain('Cada leitura já sai do estoque.')
  })

  it('reads the label of the request; finds a portion by its label; an unknown label is "Lote não encontrado."', async () => {
    // Case 27
    const get = vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ portion_number: 2 }))
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse())
    vi.spyOn(inventoryService, 'getLotByCode').mockResolvedValue(lotByCode())
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })
    expect(get).toHaveBeenLastCalledWith(LOT_ID, 4)
    expect(text()).toContain('Saiu do estoque: Porção 4 de 10')
    wrapper!.unmount()

    await mountDialog({ lotCode: 'OP-2026-084', portionLabel: 'Porção 2 de 4' })
    expect(get).toHaveBeenLastCalledWith(LOT_ID, 2)
    wrapper!.unmount()

    await mountDialog({ lotCode: 'OP-2026-084', portionLabel: 'Porção 7 de 4' })
    expect(text()).toContain('Lote não encontrado.')
  })

  it('says the readings go into the order', async () => {
    await mountDialog({ order: { id: ORDER_ID, code: 'OP-2026-095' } })
    expect(text()).toContain('As leituras entram na OP-2026-095.')
  })

  it('"Digitar código" finds the lot, shows the grid, and a used portion offers the return', async () => {
    // Case 28
    vi.spyOn(inventoryService, 'getLotByCode').mockResolvedValue(lotByCode())
    const used = labelUse({ portion_number: 3, portion_label: 'Porção 3 de 4', actor_name: 'Ana' })
    const get = vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(
      labelInfo({ portion_number: 3, can_use: false, use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [used] }),
    )
    await mountDialog()
    await click('Digitar código')
    const number = dialog().querySelector<HTMLInputElement>('input[inputmode="numeric"]')!
    number.value = '84'
    number.dispatchEvent(new Event('input'))
    await flushPromises()
    await click('Buscar')

    expect(text()).toContain('3 de 4 porções de 0,5 kg')
    expect(text()).toContain('Qual porção está na mão?')
    const portion = [...dialog().querySelectorAll<HTMLElement>('[data-part="portion"]')][2]!
    expect(portion.textContent).toContain('usada')
    portion.click()
    await flushPromises()
    await click('Ver a porção 3')

    expect(get).toHaveBeenCalledWith(LOT_ID, 3)
    expect(text()).toContain('Porção 3 de 4 de Molho de Tomate Rústico. Lida por Ana')
    expect(text()).toContain('Devolver ao estoque?')
  })

  it('shows the texts of the panels', async () => {
    // Case 29: A07, A08 (whole lot)
    const earlier = labelUse({ quantity: '2.000', remaining_quantity: '2.000', actor_name: 'Ana Souza' })
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValueOnce(wholeInfo({ uses: [earlier] }))
    await mountDialog({ lotId: LOT_ID, portionNumber: 1 })
    expect(text()).toContain('Quanto você está tirando?')
    expect(text()).toContain('A etiqueta continua guardada até o pote acabar. Não existe etiqueta de sobra no lote inteiro.')
    await click('Devolver')
    expect(text()).toContain('De qual leitura?')
    expect(text()).toContain('Ana Souza tirou 2 kg')
    expect(text()).toContain('Ainda pode devolver até 2 kg')
    expect(text()).toContain('Quanto volta para o pote?')
    wrapper!.unmount()

    // A09 (leftover) and A13 (completed order)
    const use = labelUse({ reference: { id: ORDER_ID, code: 'OP-2026-091' } })
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(use)
    vi.spyOn(inventoryService, 'returnLabel').mockResolvedValue({
      use,
      corrected_lot: { id: LOT_ID, code: 'OP-2026-091', item_name: 'Lasanha Bolonhesa', expires_at: '2026-12-08T10:00:00Z' },
    })
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })
    await click('Sobra')
    expect(text()).toContain('Etiquetar sobra')
    expect(text()).toContain('Quanto sobrou?')
    expect(text()).toContain('Menor que a etiqueta (0,5 kg)')
    expect(text()).toContain('A etiqueta nova sai no mesmo lote e com a mesma validade')
    wrapper!.unmount()

    vi.mocked(inventoryService.getLabel).mockResolvedValue(labelInfo({ can_use: false, use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [use] }))
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })
    await click('Devolver ao estoque')
    expect(text()).toContain('Porção 4 devolvida ao estoque')
    expect(text()).toContain('Ela estava na OP-2026-091 (Lasanha Bolonhesa), já concluída.')
    await click('Ler a etiqueta certa')
    expect(text()).toContain('Leia a etiqueta usada de verdade na OP-2026-091.')
    wrapper!.unmount()

    // A14 (expired lot)
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ can_use: false, use_refusal: 'LABEL_LOT_EXPIRED', lot_status: 'expired' }))
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })
    expect(text()).toContain('Lote vencido. Não pode ser usado.')
    await click('Descartar lote')
    expect(text()).toContain('O lote venceu e não pode ser usado.')
    expect(text()).toContain('Esta ação não pode ser desfeita. Quem confirmar fica registrado como autor do descarte.')
  })

  it('"Ver lote" closes the dialog and opens the lot', async () => {
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const use = labelUse()
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(use)
    vi.spyOn(inventoryService, 'labelLeftover').mockResolvedValue({ use: { ...use, can_label_leftover: false, can_return: false }, portion: { id: LOT_ID, number: 11, label: 'Sobra' } })
    const open = await mountDialog({ lotId: LOT_ID, portionNumber: 4 })
    await click('Sobra')
    const input = dialog().querySelector<HTMLInputElement>('[data-part="leftover-panel"] input')!
    input.value = '0,2'
    input.dispatchEvent(new Event('input'))
    input.dispatchEvent(new Event('blur'))
    await flushPromises()
    await click('Etiquetar sobra de 0,2 kg')
    expect(text()).toContain('Sobra etiquetada: 0,2 kg')
    expect(text()).toContain('sobra de 0,2 kg')
    await click('Ver lote')
    expect(open.value).toBe(false)
  })
})
