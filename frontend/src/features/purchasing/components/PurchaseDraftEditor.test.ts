import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { BOX, line, purchase, recommendations, TINS_REF } from '../purchase.fixtures'
import { purchaseService } from '../service'
import type { Purchase, PurchaseDraftValues } from '../types'
import PurchaseDraftEditor from './PurchaseDraftEditor.vue'

let wrapper: VueWrapper | undefined
let router: Router
let events: { notice: string[]; reload: number }

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

interface Origin {
  seed?: PurchaseDraftValues | null
  sourceList?: { id: string | null; name: string } | null
}

async function mountEditor(saved: Purchase | null = null, origin: Origin = {}) {
  if (!vi.isMockFunction(purchaseService.getRecommendations)) vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(0))
  events = { notice: [], reload: 0 }
  const stub = { render: () => null }
  const Editor = defineComponent({
    setup: () => () =>
      h(PurchaseDraftEditor, { purchase: saved, ...origin, onNotice: (m: string) => events.notice.push(m), onReload: () => (events.reload += 1) }),
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: stub },
      { path: '/compras/nova', name: 'compras-nova', component: Editor },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: Editor },
    ],
  })
  await router.push(saved ? `/compras/${saved.id}` : '/compras/nova')
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label) as HTMLButtonElement | undefined
const click = async (label: string) => {
  const node = button(label)
  expect(node, `button "${label}"`).toBeTruthy()
  node!.click()
  await flushPromises()
}
const nameInput = () => document.querySelector<HTMLInputElement>('input[name="purchase-name"]')!
const type = async (input: HTMLInputElement, value: string) => {
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

describe('PurchaseDraftEditor (Purchasing 06 §9.2)', () => {
  it('shows a new purchase with the title, the draft badge, "Ainda não salva", empty cards and "Descartar"', async () => {
    // case 32
    await mountEditor()

    expect(document.querySelector('h1')!.textContent).toBe('Nova compra')
    expect(document.body.textContent).toContain('Rascunho')
    expect(document.body.textContent).toContain('Ainda não salva')
    expect(document.body.textContent).toContain('Nenhum insumo na compra')
    expect(button('Descartar')).toBeTruthy()
    expect(button('Fazer compra')!.disabled).toBe(true)
  })

  it('shows a saved draft with code, author, lines and total', async () => {
    // case 33
    await mountEditor(purchase())

    expect(document.body.textContent).toContain('CP-0043 · Criada por Marina Lopes')
    expect(document.body.textContent).toContain('Salva às')
    expect(document.body.textContent).toContain('Farinha de trigo')
    expect(document.querySelector('[data-part="total"]')!.textContent).toContain('65,80')
    expect(button('Descartar rascunho')).toBeTruthy()
  })

  it('shows "Alterações não salvas" and enables "Salvar rascunho" after editing the name', async () => {
    // case 34
    await mountEditor(purchase())
    expect(button('Salvar rascunho')!.disabled).toBe(true)

    await type(nameInput(), 'Outro nome')

    expect(document.body.textContent).toContain('Alterações não salvas')
    expect(button('Salvar rascunho')!.disabled).toBe(false)
  })

  it('refuses a blank name on save: error on the field, focus on it, no API call', async () => {
    // case 35
    const update = vi.spyOn(purchaseService, 'updatePurchase')
    await mountEditor(purchase())
    await type(nameInput(), '   ')

    await click('Salvar rascunho')

    expect(update).not.toHaveBeenCalled()
    expect(document.body.textContent).toContain('Informe o nome da compra')
    expect(document.activeElement).toBe(nameInput())
  })

  it('opens the line with the error when a quantity is blank', async () => {
    // case 36
    const update = vi.spyOn(purchaseService, 'updatePurchase')
    await mountEditor(purchase({ items: [{ ...purchase().items[0]!, quantity: '2.000' }] }))
    document.querySelector<HTMLButtonElement>('button[aria-label="Abrir Farinha de trigo"]')!.click()
    await flushPromises()
    await type(document.querySelector<HTMLInputElement>('input[name^="quantity-"]')!, '')

    await click('Salvar rascunho')

    expect(update).not.toHaveBeenCalled()
    expect(document.body.textContent).toContain('Informe a quantidade.')
    expect(document.querySelector('input[name^="quantity-"]')).toBeTruthy()
  })

  it('confirms before "Fazer compra": confirm calls the API, cancel calls nothing', async () => {
    // case 37
    const confirm = vi.spyOn(purchaseService, 'confirmPurchase').mockResolvedValue({ ...purchase(), status: 'placed' })
    await mountEditor(purchase())

    await click('Fazer compra')
    expect(document.body.textContent).toContain('Fazer a compra?')
    await click('Continuar editando')
    expect(confirm).not.toHaveBeenCalled()

    await click('Fazer compra')
    const confirmButtons = [...document.body.querySelectorAll('button')].filter((node) => node.textContent?.trim() === 'Fazer compra')
    confirmButtons.at(-1)!.click()
    await flushPromises()

    expect(confirm).toHaveBeenCalledWith(purchase().id, purchase().updated_at)
    expect(events.notice).toHaveLength(1)
  })

  it('opens the discard confirmation with the code', async () => {
    // case 38
    const remove = vi.spyOn(purchaseService, 'discardPurchase').mockResolvedValue(undefined)
    await mountEditor(purchase())

    await click('Descartar rascunho')

    expect(document.body.textContent).toContain('Descartar o rascunho?')
    expect(document.body.textContent).toContain('CP-0043')
    expect(remove).not.toHaveBeenCalled()
  })

  it('shows the alert with "Recarregar e descartar minhas alterações" on PURCHASE_CHANGED and asks the screen to reload', async () => {
    // case 39
    vi.spyOn(purchaseService, 'updatePurchase').mockRejectedValue(new ApiError(409, 'PURCHASE_CHANGED', 'Outra pessoa alterou esta compra.'))
    await mountEditor(purchase())
    await type(nameInput(), 'Outro nome')

    await click('Salvar rascunho')
    expect(document.body.textContent).toContain('Outra pessoa alterou esta compra.')

    await click('Recarregar e descartar minhas alterações')
    expect(events.reload).toBe(1)
    expect(document.body.textContent).not.toContain('Outra pessoa alterou esta compra.')
  })

  it('asks "Sair sem salvar?" when leaving with changes', async () => {
    // case 40
    await mountEditor(purchase())
    await type(nameInput(), 'Outro nome')

    await router.push('/compras').catch(() => undefined)
    await flushPromises()

    expect(document.body.textContent).toContain('Sair sem salvar?')
    expect(router.currentRoute.value.name).toBe('compras-compra')

    await click('Sair sem salvar')
    expect(router.currentRoute.value.name).toBe('compras-lista')
  })

  it('does not ask when leaving a clean draft', async () => {
    await mountEditor(purchase())
    await router.push('/compras')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-lista')
    expect(line().key).toBeTruthy()
  })

  it('puts the suggestion card between "Dados da compra" and "Insumos da compra"', async () => {
    // case 17
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(2))
    await mountEditor()

    const headings = [...document.querySelectorAll('h2, h3')].map((node) => node.textContent?.trim())
    const data = headings.findIndex((text) => text?.includes('Dados da compra'))
    const cards = headings.findIndex((text) => text?.includes('Sugestão de Compras'))
    const items = headings.findIndex((text) => text?.includes('Insumos da compra'))
    expect(data).toBeGreaterThanOrEqual(0)
    expect(cards).toBeGreaterThan(data)
    expect(items).toBeGreaterThan(cards)
  })

  it('adds an included suggestion as an open line and takes it off the card; removing the line brings it back', async () => {
    // case 18
    vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(2))
    vi.spyOn(purchaseService, 'listItemSuppliers').mockResolvedValue([])
    vi.spyOn(purchaseService, 'getItemPackages').mockResolvedValue([])
    await mountEditor()

    document.querySelector<HTMLButtonElement>('button[aria-label="Incluir Insumo 1 na compra"]')!.click()
    await flushPromises()

    expect(document.querySelector('ul[aria-label="Insumos da compra"] li')!.textContent).toContain('Insumo 1')
    expect(document.querySelector('button[aria-label="Incluir Insumo 1 na compra"]')).toBeNull()
    expect(document.querySelector('input[name^="quantity-"]')).toBeTruthy()

    document.querySelector<HTMLButtonElement>('button[aria-label="Remover Insumo 1"]')!.click()
    await flushPromises()
    expect(document.querySelector('button[aria-label="Incluir Insumo 1 na compra"]')).toBeTruthy()
  })

  describe('made from a list (Purchasing 17 §9.2)', () => {
    const LIST = { id: '11111111-1111-4111-8111-111111111111', name: 'Hortifrúti da semana' }
    const seed = (): PurchaseDraftValues => ({
      name: LIST.name,
      description: '',
      lines: [
        line({ quantity: '' }),
        line({ key: 'k2', item: { ...TINS_REF, id: 'k2', name: 'Lata', unit: 'un', base_unit: 'un' }, quantity: '', packages: [BOX], measure: 'unit:un' }),
      ],
    })

    it('says where the purchase came from before saving', async () => {
      // case 12
      await mountEditor(null, { seed: seed(), sourceList: LIST })

      expect(document.querySelector('header')!.textContent).toContain('Criada a partir da lista Hortifrúti da semana · ainda não salva')
      expect(document.body.textContent).toContain('Alterações não salvas')
      expect(nameInput().value).toBe('Hortifrúti da semana')
    })

    it('says "CP-0047 · da lista …" once saved', async () => {
      // case 13
      await mountEditor(purchase({ code: 'CP-0047', source_list: LIST }))

      const text = document.querySelector('header')!.textContent
      expect(text).toContain('CP-0047 · da lista Hortifrúti da semana · Criada por Marina Lopes')
    })

    it('counts the lines with a zero quantity in the footer and writes "0 kg" in the summary', async () => {
      // case 14
      await mountEditor(null, { seed: seed(), sourceList: LIST })

      expect(document.body.textContent).toContain('2 insumos')
      expect(document.body.textContent).toContain('2 com quantidade zerada')
      expect(document.querySelector('[data-part="quantity"]')!.textContent).toContain('0 kg')
    })

    it('refuses to save while a quantity is blank: the message on the first line and no POST', async () => {
      // case 15
      const create = vi.spyOn(purchaseService, 'createPurchase')
      await mountEditor(null, { seed: seed(), sourceList: LIST })

      await click('Salvar rascunho')

      expect(create).not.toHaveBeenCalled()
      expect(document.querySelector(`[data-key="${line().key}"]`)!.textContent).toContain('Informe a quantidade.')
    })
  })
})
