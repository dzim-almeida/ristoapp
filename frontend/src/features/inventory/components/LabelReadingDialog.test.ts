import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'

import { LOT_ID, ORDER_ID, WHOLE_LOT_ID, labelInfo, labelUse, lotByCode, wholeInfo } from '../label-reading.fixtures'
import { inventoryService } from '../service'
import LabelReadingDialog from './LabelReadingDialog.vue'

let wrapper: VueWrapper | undefined

/** A session with the given role: the dialog reads it from the auth store (Inventory 42). */
function signIn(role: 'admin' | 'stockist') {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
}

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

beforeEach(() => signIn('admin'))

describe('LabelReadingDialog (Inventory 41 §10.3 · total take)', () => {
  it('opens with the title, the description and both tabs; "Concluir" only with readings', async () => {
    // Case 26
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse())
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
    expect(text()).toContain('Porção baixada.')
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

  it('"Digitar código" finds the lot and shows the grid; a used portion is refused, with no return', async () => {
    // Case 28, changed by Inventory 41 §10.3 · case 05: "já usada" is only a refusal
    vi.spyOn(inventoryService, 'getLotByCode').mockResolvedValue(lotByCode())
    const used = labelUse({ portion_number: 3, portion_label: 'Porção 3 de 4', actor_name: 'Ana' })
    const get = vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(
      labelInfo({ portion_number: 3, can_use: false, use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [used] }),
    )
    const post = vi.spyOn(inventoryService, 'useLabel')
    await mountDialog()
    await click('Digitar código')
    const number = dialog().querySelector<HTMLInputElement>('input[inputmode="numeric"]')!
    number.value = '84'
    number.dispatchEvent(new Event('input'))
    await flushPromises()
    await click('Buscar')

    expect(text()).toContain('3 de 4 porções de 0,5 kg')
    const portion = [...dialog().querySelectorAll<HTMLElement>('[data-part="portion"]')][2]!
    expect(portion.textContent).toContain('usada')
    portion.click()
    await flushPromises()
    await click('Ver a porção 3')

    expect(get).toHaveBeenCalledWith(LOT_ID, 3)
    expect(post).not.toHaveBeenCalled()
    expect(text()).not.toContain('Devolver')
    expect(text()).not.toContain('Sobra')
  })

  it('shows no quantity, return, leftover or undo in the panels (Inventory 41 §10.3)', async () => {
    // Case 29, changed: the whole lot is taken in one reading
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(wholeInfo())
    const post = vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse({ portion_label: 'Lote inteiro' }))
    await mountDialog({ lotId: WHOLE_LOT_ID, portionNumber: 1 })

    expect(post).toHaveBeenCalledWith({ lot_id: WHOLE_LOT_ID, portion_number: 1 })
    expect(text()).toContain('Pote baixado: o lote acabou.')
    expect(text()).not.toContain('Quanto você está tirando?')
    expect(text()).not.toContain('Devolver')
    expect(text()).not.toContain('Desfazer')
    expect(text()).not.toContain('Sobra')
    expect(text()).not.toContain('Quanto sobrou?')
  })

  it('discards an expired lot only with a justification of at least 10 characters', async () => {
    // Case 06 (Inventory 41 §16): the button stays disabled until the justification is enough
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ can_use: false, use_refusal: 'LABEL_LOT_EXPIRED', lot_status: 'expired' }))
    const discard = vi.spyOn(inventoryService, 'discardLot').mockResolvedValue({} as never)
    await mountDialog({ lotId: LOT_ID, portionNumber: 4 })
    await click('Descartar lote')

    expect(text()).toContain('O lote venceu e não pode ser usado.')
    const panelButton = () => dialog().querySelector<HTMLButtonElement>('[data-part="discard-panel"] button:last-of-type')!
    expect(panelButton().disabled).toBe(true)

    const field = dialog().querySelector<HTMLTextAreaElement>('#discard-justification')!
    field.value = 'Venceu na câmara'
    field.dispatchEvent(new Event('input'))
    await flushPromises()
    expect(panelButton().disabled).toBe(false)

    panelButton().click()
    await flushPromises()
    expect(discard).toHaveBeenCalledWith(LOT_ID, 'Venceu na câmara')
  })

  it('"Ver lote" is gone: the dialog only closes', async () => {
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse())
    const open = await mountDialog({ lotId: LOT_ID, portionNumber: 4 })
    expect(text()).not.toContain('Ver lote')
    await click('Concluir · 1 etiqueta lida')
    expect(open.value).toBe(false)
  })
})

describe('LabelReadingDialog · who types the code (Inventory 42)', () => {
  it('the stockist reads by camera only, and a damaged QR goes to the admin', async () => {
    signIn('stockist')
    await mountDialog()

    expect(document.querySelector('[role="radio"]')).toBeNull()
    expect(text()).toContain('Não conseguiu ler? Peça ao admin para ler esta etiqueta pelo código.')
  })

  it('the admin keeps "Digitar código" next to the camera, with no help line', async () => {
    signIn('admin')
    await mountDialog()

    expect(text()).toContain('Digitar código')
    expect(text()).not.toContain('Não conseguiu ler?')
  })
})
