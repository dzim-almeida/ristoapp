import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { line, purchase } from '../purchase.fixtures'
import { purchaseService } from '../service'
import type { Purchase } from '../types'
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

async function mountEditor(saved: Purchase | null = null) {
  events = { notice: [], reload: 0 }
  const stub = { render: () => null }
  const Editor = defineComponent({
    setup: () => () =>
      h(PurchaseDraftEditor, { purchase: saved, onNotice: (m: string) => events.notice.push(m), onReload: () => (events.reload += 1) }),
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
})
