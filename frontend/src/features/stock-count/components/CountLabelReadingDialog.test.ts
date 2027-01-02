import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { COUNT_LABEL_READ, countLabel, POT_LABEL } from '../test-support/fixtures'
import { stockCountService } from '../service'
import CountLabelReadingDialog from './CountLabelReadingDialog.vue'

const ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
const OTHER_ITEM = { id: '0f1a2b3c-4d5e-4f6a-8b7c-8d9e0f1a2b3c', name: 'Creme de Confeiteiro', status: 'counted' as const, version: 1 }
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

async function mountDialog() {
  const open = ref(true)
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(CountLabelReadingDialog, { executionId: ID, open: open.value, 'onUpdate:open': (value: boolean) => (open.value = value) }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return open
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const text = () => dialog().textContent ?? ''
const button = (label: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === label)!
const input = (selector: string) => dialog().querySelector<HTMLInputElement>(selector)!

async function typeCode(number: string, portion: string) {
  ;[...dialog().querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.includes('Digitar código'))!.click()
  await flushPromises()
  const lot = input('input[placeholder="084"]')
  lot.value = number
  lot.dispatchEvent(new Event('input'))
  const part = input('input[aria-label="Número da porção"]')
  part.value = portion
  part.dispatchEvent(new Event('input'))
  await flushPromises()
  button('Ler').click()
  await flushPromises()
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

beforeEach(() => {
  signIn('admin')
  vi.spyOn(stockCountService, 'getLabelOwner').mockResolvedValue({ itemName: 'Creme de Confeiteiro', lotCode: 'L-0240' })
})

describe('CountLabelReadingDialog', () => {
  it('reads by the typed code and counts the readings and the items', async () => {
    // Stock-Count 19 · case 08
    const year = new Date().getFullYear()
    const read = vi
      .spyOn(stockCountService, 'readCountLabel')
      .mockResolvedValueOnce(COUNT_LABEL_READ)
      .mockResolvedValueOnce({ label: countLabel({ portion_id: 'b1c2d3e4-f5a6-4b7c-8d8e-9f0a1b2c3d4e', label: 'Porção 2' }), item: COUNT_LABEL_READ.item })
      .mockResolvedValueOnce({ label: countLabel({ portion_id: 'c2d3e4f5-a6b7-4c8d-9e9f-0a1b2c3d4e5f', label: 'Porção 3', already_used: true }), item: COUNT_LABEL_READ.item })
      .mockResolvedValueOnce({ label: POT_LABEL, item: OTHER_ITEM })
    const open = await mountDialog()
    expect(text()).toContain('Leia em qualquer ordem. Cada etiqueta entra sozinha no insumo dela.')
    expect(button('Fechar')).toBeTruthy()

    await typeCode('231', '1')
    expect(read).toHaveBeenLastCalledWith(ID, { code: `OP-${year}-231-1` })
    // F16 (2026-12-04): a good reading empties the code, so the next one is not typed after it
    expect(input('input[placeholder="084"]').value).toBe('')
    expect(input('input[aria-label="Número da porção"]').value).toBe('')
    await typeCode('231', '2')
    await typeCode('231', '3')
    await typeCode('240', '')
    expect(read).toHaveBeenLastCalledWith(ID, { code: `OP-${year}-240` })

    expect(dialog().querySelector('[data-part="read-count"]')!.textContent).toBe('Lidas · 4 em 2 insumos')
    // F19 (2026-12-04): the dialog counts only its own readings, and says so
    expect(text()).toContain('Contado · 3 etiquetas lidas agora')
    expect(text()).toContain('Já usada. Fica como pendência para o administrador.')
    expect(dialog().querySelectorAll('[data-status="used"]')).toHaveLength(1)

    button('Concluir leitura · 4 etiquetas').click()
    await flushPromises()
    expect(open.value).toBe(false)
  })

  it('asks the weight of the pot in place of the camera', async () => {
    // Stock-Count 19 · case 06
    const read = vi
      .spyOn(stockCountService, 'readCountLabel')
      .mockRejectedValueOnce(new ApiError(422, 'LABEL_WEIGHT_REQUIRED', 'Pese o pote e informe o peso.'))
      .mockResolvedValueOnce({ label: POT_LABEL, item: OTHER_ITEM })
    await mountDialog()
    await typeCode('240', '')

    expect(text()).toContain('Pote lido: informe o peso')
    expect(text()).toContain('Desconte o peso do pote vazio. Zero é um peso válido: o pote acabou.')
    button('Salvar e continuar lendo').click()
    await flushPromises()
    expect(text()).toContain('Informe o peso do conteúdo.')
    expect(read).toHaveBeenCalledTimes(1)

    // Stock-Count 70, Revisão 4: the pot has the name of its item, and the weight its unit
    expect(dialog().querySelector('[data-part="pot-item"]')!.textContent).toBe('Creme de Confeiteiro')
    expect(text()).toContain('Lote inteiro · L-0240')
    const weight = dialog().querySelector<HTMLInputElement>('[data-part="pot-weight"] input')!
    weight.value = '1,25'
    weight.dispatchEvent(new Event('input'))
    weight.dispatchEvent(new Event('blur'))
    await flushPromises()
    button('Salvar e continuar lendo').click()
    await flushPromises()
    expect(read).toHaveBeenLastCalledWith(ID, expect.objectContaining({ weight_unit: 'kg' }))
    expect(dialog().querySelector('[data-part="read-list"]')!.textContent).toContain('Lote inteiro · 1,25 kg')
  })

  it('shows a refused label as a red row', async () => {
    vi.spyOn(stockCountService, 'readCountLabel').mockRejectedValue(
      new ApiError(422, 'LABEL_ITEM_NOT_IN_COUNT', 'Esta etiqueta é de Fundo de Peixe, que não está nesta contagem.'),
    )
    await mountDialog()
    await typeCode('77', '1')
    expect(dialog().querySelector('[data-status="refused"]')!.textContent).toContain('Esta etiqueta é de Fundo de Peixe, que não está nesta contagem.')
    expect(button('Fechar')).toBeTruthy()
  })
})

describe('CountLabelReadingDialog · who types the code (Inventory 42)', () => {
  it('the stockist reads by camera only, with no code field, and a damaged QR goes to the admin', async () => {
    signIn('stockist')
    await mountDialog()

    expect(document.querySelector('[role="radio"]')).toBeNull()
    expect(document.querySelector('[data-part="code-entry"]')).toBeNull()
    // Said once, by the scanner itself (Stock-Count 70, Revisão 4)
    expect(text()).not.toMatch(/Aponte a câmera.*Aponte a câmera/s)
    // Stock-Count 32 §10.9 (texto da E07n; a E10n do celular diz "QR danificado? Chame o administrador.", divergência registrada)
    expect(text()).toContain('QR danificado ou ilegível? Chame o administrador para ler a etiqueta.')
  })

  it('the admin keeps "Digitar código"', async () => {
    signIn('admin')
    await mountDialog()

    expect(text()).toContain('Digitar código')
    expect(text()).not.toContain('QR danificado ou ilegível?')
  })
})
