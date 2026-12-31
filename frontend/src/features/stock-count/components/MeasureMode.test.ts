import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, shallowReactive } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { createSaveTracker } from '../composables/useSaveTracker'
import { stockCountService } from '../service'
import { BOX_12, executionItem, PENDING_ITEM, SEMI_ITEM } from '../test-support/fixtures'
import { signIn } from '../test-support/test-utils'
import type { ExecutionItem } from '../types'
import MeasureMode from './MeasureMode.vue'

const ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
const PACKS = [BOX_12, { ...BOX_12, id: '1a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Engradado', factor: '24.0000' }, { ...BOX_12, id: '2a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Palete', factor: '480.0000' }]
const BEER = executionItem({ status: 'pending', version: 1, measurements: [], total: null, item: { ...executionItem().item, packages: PACKS } })

let wrapper: VueWrapper
let app: HTMLElement
type Props = { -readonly [K in keyof InstanceType<typeof MeasureMode>['$props']]: InstanceType<typeof MeasureMode>['$props'][K] }
let state: Props

beforeEach(() => {
  setActivePinia(createPinia())
  signIn('stockist')
  app = document.createElement('div')
  app.id = 'app'
  document.body.append(app)
})
afterEach(() => {
  wrapper.unmount()
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function open(items: ExecutionItem[], props: Partial<Props> = {}, failure?: Error) {
  const list = vi.spyOn(stockCountService, 'listAllExecutionItems').mockResolvedValue(items)
  if (failure) list.mockRejectedValueOnce(failure)
  vi.spyOn(stockCountService, 'saveMeasurements').mockImplementation(async (_id, itemId, body) => ({
    ...items.find((item) => item.id === itemId)!,
    status: 'counted',
    total: '1.000',
    version: body.version + 1,
  }))
  state = shallowReactive<Props>({
    executionId: ID, groupId: 'g1', groupName: 'Bebidas', tracker: createSaveTracker(), closed: null, canSend: true, sending: false, sendError: null, nextGroupName: null, onSaved: () => {},
    ...props,
  })
  wrapper = mount(() => h(BaseTooltipProvider, () => h(MeasureMode, { ...state })), {
    attachTo: app,
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}
const screen = () => document.querySelector<HTMLElement>('[data-part="measure-mode"]')!
const part = (name: string) => screen().querySelector<HTMLElement>(`[data-part="${name}"]`)
const text = (node: Element | null | undefined) => node?.textContent?.replace(/\s+/g, ' ').trim()
const button = (label: string, root: ParentNode = document) => [...root.querySelectorAll('button')].find((node) => text(node) === label || node.getAttribute('aria-label') === label)
async function tap(...labels: string[]) {
  for (const label of labels) {
    button(label)!.click()
    await flushPromises()
  }
}
async function key(value: string) {
  ;(document.activeElement ?? document.body).dispatchEvent(new KeyboardEvent('keydown', { key: value, bubbles: true, cancelable: true }))
  await flushPromises()
}
const title = () => text(screen().querySelector('h2'))

describe('MeasureMode', () => {
  it('shows one item with a pad of its own, no text field, and the focus on the name of the item', async () => {
    // Stock-Count 70 · case 12
    await open([BEER, PENDING_ITEM])
    expect(title()).toBe('Insumo 1 de 2: Cerveja Long Neck 355 ml')
    expect(document.activeElement).toBe(screen().querySelector('h2'))
    expect(screen().querySelector('input, textarea, select, [contenteditable]')).toBeNull()
    expect(app.hasAttribute('inert')).toBe(true)
    expect(button('Próximo item')!.disabled).toBe(true)
    expect(button('Diminuir un')!.disabled).toBe(true)

    await tap('1', '2', 'Aumentar un')
    expect(text(part('value'))).toBe('13un')
    await tap('Apagar', 'Próximo item')
    expect(title()).toBe('Insumo 2 de 2: Farinha de Trigo')
    expect(document.activeElement).toBe(screen().querySelector('h2'))
    expect(text(part('mode-position'))).toBe('Insumo 2 de 2')
    wrapper.unmount()
    expect(app.hasAttribute('inert')).toBe(false)
  })

  it('takes a real keyboard: digits, comma, backspace, and Enter is "Próximo item"', async () => {
    // Stock-Count 70 · case 12
    await open([PENDING_ITEM, { ...BEER, position: 3 }])
    for (const value of ['1', '.', '5', '7', 'Backspace']) await key(value)
    expect(text(part('value'))).toBe('1,5kg')
    await key('Enter')
    expect(stockCountService.saveMeasurements).toHaveBeenCalledWith(ID, PENDING_ITEM.id, { version: 1, measurements: [{ quantity: '1.5', unit: 'kg' }] })
    // Blank: Enter does nothing
    await key('Enter')
    expect(title()).toContain('Cerveja')
    // On a button reached by Tab, Enter belongs to the button
    await key('4')
    button('Pular')!.focus()
    await key('Enter')
    expect(stockCountService.saveMeasurements).toHaveBeenCalledTimes(1)
  })

  it('changes the unit in one tap, keeps many packages under "Mais" and refuses a fraction of a gram', async () => {
    // Stock-Count 70 · case 12
    await open([BEER, PENDING_ITEM])
    const units = () => [...part('units')!.querySelectorAll('button')].map((node) => text(node))
    expect(units()).toEqual(['un', 'Caixa12 un', 'Mais'])
    await tap('Mais unidades e fardos')
    const dialog = document.querySelector('[role="dialog"]')!
    await key('7')
    expect(text(part('value'))).toContain('Sem valor')
    button('Palete480 un', dialog)!.click()
    await flushPromises()
    expect(units()).toEqual(['un', 'Palete480 un', 'Mais'])
    await tap('2')
    expect(text(part('sum'))).toBe('Total: 960 un')
    await tap('Próximo item')

    await tap('1', 'Vírgula', '5', 'g')
    expect(text(part('mode-error'))).toBe('Use gramas ou mililitros inteiros.')
    expect(button('Vírgula')!.disabled).toBe(true)
    expect(button('Próximo item')!.disabled).toBe(true)
  })

  it('adds another quantity, shows the sum, and changes or removes one', async () => {
    // Stock-Count 70 · case 12
    await open([BEER])
    await tap('3', 'Caixa12 un', 'Somar outra', '2')
    expect(text(part('part-position'))).toBe('Quantidade 2 de 2')
    expect(text(part('parts'))).toBe('3 × Caixa + 2 un= 38 un')
    part('parts')!.click()
    await flushPromises()
    await tap('Remover 2 un')
    expect(text(document.querySelector('[data-part="parts-total"]'))).toBe('Total36 un')
    await tap('Alterar 3 × Caixa', '4', 'Próximo item')
    expect(stockCountService.saveMeasurements).toHaveBeenCalledWith(ID, BEER.id, { version: 1, measurements: [{ quantity: '4', package_id: BOX_12.id }] })
  })

  it('shows the current stock only when the API sends it, never of a semi-prepared item', async () => {
    // Stock-Count 70 · case 12
    await open([{ ...BEER, expected: '41.000' } as ExecutionItem])
    expect(text(part('expected'))).toBe('Estoque atual: 41 un')
    wrapper.unmount()
    await open([BEER])
    expect(part('expected')).toBeNull()
    wrapper.unmount()
    await open([{ ...SEMI_ITEM, status: 'pending', labels_read: 0, expected: '2.000' } as ExecutionItem])
    expect(part('expected')).toBeNull()
  })

  it('counts a semi-prepared item by its labels', async () => {
    // Stock-Count 70 · case 11
    await open([{ ...SEMI_ITEM, status: 'pending', labels_read: 0, measurements: [], total: null }])
    expect(text(part('labels'))).toBe('Nenhuma etiqueta lida')
    expect(button('Ler etiquetas')).toBeDefined()
    expect(button('Somar outra')).toBeUndefined()
    await tap('Não há etiquetas')
    expect(stockCountService.saveMeasurements).toHaveBeenCalledWith(ID, SEMI_ITEM.id, expect.objectContaining({ measurements: [] }))
    expect(title()).toBe('Grupo finalizado')
  })

  it('ends the group: skipped items to go back to, then "Enviar grupo", which it only asks for', async () => {
    // Stock-Count 70 · case 13
    await open([BEER, PENDING_ITEM], { nextGroupName: 'Secos' })
    await tap('5', 'Próximo item', 'Pular')
    expect(title()).toBe('Você pulou 1 insumo')
    expect(text(part('mode-summary'))).toBe('contado1pulado1')
    expect(button('Enviar grupo')).toBeUndefined()
    expect(button('Próximo grupo')).toBeDefined()
    expect(document.activeElement).toBe(screen().querySelector('h2'))
    await tap('Medir agora')
    expect(title()).toContain('Farinha de Trigo')
    await tap('2', 'Próximo item')
    expect(title()).toBe('Grupo finalizado')
    await tap('Enviar grupo', 'Próximo grupo', 'Sair do modo medição')
    expect(Object.keys(wrapper.getComponent(MeasureMode).emitted())).toEqual(expect.arrayContaining(['send', 'nextGroup', 'exit']))
    await tap('Revisar medições')
    expect(title()).toContain('Insumo 1 de 2')
  })

  it('opens at the end when the group is all counted, with no next group in the last one', async () => {
    // Stock-Count 70 · case 13
    await open([executionItem()], { canSend: false })
    expect(title()).toBe('Grupo finalizado')
    expect(button('Próximo grupo')).toBeUndefined()
    expect(button('Enviar grupo')).toBeUndefined()
  })

  it('flags the item that did not save, from the next one and at the end', async () => {
    // Stock-Count 70 · case 09
    await open([BEER, PENDING_ITEM])
    vi.mocked(stockCountService.saveMeasurements).mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'x'))
    await tap('5', 'Próximo item')
    expect(text(part('mode-attention'))).toBe('Atenção: Cerveja Long Neck 355 ml Ver')
    await tap('Pular')
    expect(text(part('mode-attention-list'))).toContain('Cerveja Long Neck 355 ml')
    await tap('Ver Cerveja Long Neck 355 ml')
    expect(text(part('mode-error'))).toContain('Verifique a conexão.')
    await tap('Tentar de novo')
    expect(part('mode-error')).toBeNull()
    expect(stockCountService.saveMeasurements).toHaveBeenCalledTimes(2)
  })

  it('says why when the group cannot be measured any more, and what was lost', async () => {
    // Stock-Count 70 · case 13
    await open([BEER])
    await tap('5')
    state.closed = { title: 'Grupo enviado', text: 'Enviado por Ana às 14:32.' }
    await flushPromises()
    expect(title()).toBe('Grupo enviado')
    expect(text(part('lost'))).toBe('1 medição não foi salva.')
    expect(button('Revisar medições')).toBeUndefined()
  })

  it('counts each lost measurement once: the one refused on the way to the next item', async () => {
    // Stock-Count 70 · case 13
    await open([BEER, PENDING_ITEM])
    vi.mocked(stockCountService.saveMeasurements).mockRejectedValueOnce(new ApiError(403, 'CARD_NOT_YOURS', 'Este grupo é de outra pessoa.'))
    await tap('5', 'Próximo item')
    state.closed = { title: 'Este grupo não está mais com você', text: 'Este grupo é de Ana.' }
    await flushPromises()
    expect(text(part('lost'))).toBe('1 medição não foi salva.')
  })

  it('offers to read again when the group does not load', async () => {
    await open([BEER], {}, new ApiError(0, 'NETWORK_ERROR', 'x'))
    expect(screen().textContent).toContain('Não foi possível carregar o grupo')
    await tap('Tentar novamente')
    expect(title()).toContain('Cerveja')
  })
})
