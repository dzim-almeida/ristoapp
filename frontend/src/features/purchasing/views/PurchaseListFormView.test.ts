import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { LIST_ID, option, purchaseListDetail, TINS_REF } from '../purchase.fixtures'
import { purchaseService } from '../service'
import PurchaseListFormView from './PurchaseListFormView.vue'

let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(path: string) {
  const stub = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras/listas', name: 'compras-listas', component: stub },
      { path: '/compras/listas/nova', name: 'compras-listas-nova', component: PurchaseListFormView },
      { path: '/compras/listas/:listId', name: 'compras-listas-lista', component: stub },
      { path: '/compras/listas/:listId/editar', name: 'compras-listas-editar', component: PurchaseListFormView, props: true },
    ],
  })
  await router.push(path)
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

const EDIT = `/compras/listas/${LIST_ID}/editar`
const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label)
const dialogButton = (label: string) =>
  [...document.body.querySelectorAll('[role="alertdialog"] button')].find((node) => node.textContent?.trim() === label) as HTMLElement | undefined
const nameInput = () => document.querySelector<HTMLInputElement>('input[name="purchase-list-name"]')!
const notice = () => (router.options.history.state as { notice?: string }).notice

async function click(node: Element | undefined): Promise<void> {
  expect(node).toBeDefined()
  ;(node as HTMLElement).click()
  await flushPromises()
}

async function pickFromSearch(term: string): Promise<void> {
  vi.useFakeTimers()
  const input = wrapper!.get('input[placeholder="Buscar insumo por nome para adicionar à lista"]')
  await input.setValue(term)
  await vi.advanceTimersByTimeAsync(350)
  vi.useRealTimers()
  await flushPromises()
  await click(document.querySelector('[role="option"]')!)
}

describe('PurchaseListFormView (Purchasing 16 §9.1)', () => {
  it('opens the new list with "Nova lista", no "Situação", no "Excluir lista" and no "Atualizada por"', async () => {
    // case 31
    await mountView('/compras/listas/nova')

    expect(document.querySelector('h1')!.textContent).toBe('Nova lista')
    expect(document.body.textContent).not.toContain('Situação')
    expect(button('Excluir lista')).toBeUndefined()
    expect(document.body.textContent).not.toContain('Atualizada por')
    expect(document.body.textContent).toContain('Voltar para Listas de compra')
    expect(document.body.textContent).toContain('Escolha os dias para ver a próxima compra.')
    expect(document.body.textContent).toContain('Nenhum insumo na lista')
  })

  it('opens the edit form with the saved values and the "Atualizada por" line', async () => {
    // case 32
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail({ description: 'Texto' }))
    await mountView(EDIT)

    expect(document.querySelector('h1')!.textContent).toBe('Editar lista')
    expect(document.body.textContent).toMatch(/Hortifrúti da semana · Atualizada por Marina Lopes em 18\/12\/2026 às \d{2}:\d{2}/)
    expect(nameInput().value).toBe('Hortifrúti da semana')
    expect(document.querySelector<HTMLTextAreaElement>('textarea[name="purchase-list-description"]')!.value).toBe('Texto')
    expect(document.body.textContent).toContain('Situação')
    expect(document.body.textContent).toContain('Voltar para a lista')
    expect(button('Excluir lista')).toBeDefined()
  })

  it('puts an item picked in the search in the table with the price of its last purchase, and the trash button takes it out', async () => {
    // case 33
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    vi.spyOn(purchaseService, 'listPurchaseItemOptions').mockResolvedValue([option()])
    await mountView(EDIT)

    await pickFromSearch('milho')

    const rows = [...document.querySelectorAll('tbody tr')]
    const added = rows.find((row) => row.textContent?.includes('Milho em lata'))!
    expect(added.textContent).toContain('Novo')
    expect(added.textContent).toContain('R$ 3,20/un') // the price of the last purchase, known from the search
    expect(added.textContent).toContain('preço da última compra')
    expect(document.body.textContent).toContain('Alterações não salvas')

    await click(document.querySelector(`button[aria-label="Remover ${TINS_REF.name} da lista"]`)!)
    expect(document.body.textContent).not.toContain('Milho em lata')
  })

  it('puts the header "Insumos da lista" first, then the search, then the table', async () => {
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    await mountView(EDIT)

    const heading = document.querySelector('#purchase-list-items-title')!
    const search = document.querySelector('[data-field="items"] input')!
    const table = document.querySelector('[data-field="items"] table')!
    const after = (a: Element, b: Element) => Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)
    expect(after(heading, search)).toBe(true)
    expect(after(search, table)).toBe(true)
  })

  it('disables "Salvar lista" with the hint while nothing changed', async () => {
    // case 34
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    await mountView(EDIT)

    const save = button('Salvar lista') as HTMLButtonElement
    expect(save.disabled).toBe(true)
    expect(save.title).toBe('Nenhuma alteração para salvar')
    expect(document.body.textContent).toContain('Nenhuma alteração para salvar')
  })

  it('pressing Enter on an untouched edit form calls nothing', async () => {
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    const update = vi.spyOn(purchaseService, 'updatePurchaseList')
    await mountView(EDIT)

    document.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()

    expect(update).not.toHaveBeenCalled()
  })

  it('saves a changed list and opens the detail with the notice', async () => {
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    const update = vi.spyOn(purchaseService, 'updatePurchaseList').mockResolvedValue(purchaseListDetail({ name: 'Outro nome' }))
    await mountView(EDIT)

    nameInput().value = 'Outro nome'
    nameInput().dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    await click(button('Salvar lista'))

    expect(update).toHaveBeenCalledWith(LIST_ID, { expected_updated_at: '2026-12-18T17:32:00.000Z', name: 'Outro nome' })
    expect(router.currentRoute.value.name).toBe('compras-listas-lista')
    expect(notice()).toBe('Alterações salvas.')
  })

  it('asks before inactivating: "Inativar e salvar" sends status inactive, "Continuar editando" sends nothing', async () => {
    // case 35
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    const update = vi.spyOn(purchaseService, 'updatePurchaseList').mockResolvedValue(purchaseListDetail({ status: 'inactive' }))
    await mountView(EDIT)
    wrapper!.getComponent(BaseSelect).vm.$emit('update:modelValue', 'inactive')
    await flushPromises()
    expect(document.body.textContent).toContain('Lista inativa: fora do calendário.')

    await click(button('Salvar lista'))
    expect(document.body.textContent).toContain('Inativar a lista?')

    await click(dialogButton('Continuar editando'))
    expect(update).not.toHaveBeenCalled()

    await click(button('Salvar lista'))
    await click(dialogButton('Inativar e salvar'))
    expect(update).toHaveBeenCalledWith(LIST_ID, { expected_updated_at: '2026-12-18T17:32:00.000Z', status: 'inactive' })
  })

  it('"Excluir lista" explains that the purchases stay, and confirming calls the DELETE and goes to the lists', async () => {
    // case 36
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    const del = vi.spyOn(purchaseService, 'deletePurchaseList').mockResolvedValue(undefined)
    await mountView(EDIT)

    await click(button('Excluir lista'))
    expect(document.body.textContent).toContain('Excluir a lista Hortifrúti da semana?')
    expect(document.body.textContent).toContain('As compras feitas com ela continuam.')

    await click(dialogButton('Excluir lista'))

    expect(del).toHaveBeenCalledWith(LIST_ID)
    expect(router.currentRoute.value.name).toBe('compras-listas')
    expect(notice()).toBe('Lista excluída.')
  })

  it('shows the error of a failed delete inside the dialog and stays', async () => {
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    vi.spyOn(purchaseService, 'deletePurchaseList').mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Erro inesperado.'))
    await mountView(EDIT)

    await click(button('Excluir lista'))
    await click(dialogButton('Excluir lista'))

    expect(document.querySelector('[role="alertdialog"]')!.textContent).toContain('Erro inesperado.')
    expect(router.currentRoute.value.name).toBe('compras-listas-editar')
  })

  it('asks before leaving with changes: "Continuar editando" stays and "Sair sem salvar" leaves', async () => {
    // case 37
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    await mountView(EDIT)
    nameInput().value = 'Mudei'
    nameInput().dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()

    await click(button('Voltar para a lista'))
    expect(document.body.textContent).toContain('Sair sem salvar?')
    await click(dialogButton('Continuar editando'))
    expect(router.currentRoute.value.name).toBe('compras-listas-editar')

    await click(button('Cancelar'))
    await click(dialogButton('Sair sem salvar'))
    expect(router.currentRoute.value.name).toBe('compras-listas-lista')
  })

  it('leaves without asking when nothing changed', async () => {
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    await mountView(EDIT)

    await click(button('Cancelar'))

    expect(document.body.textContent).not.toContain('Sair sem salvar?')
    expect(router.currentRoute.value.name).toBe('compras-listas-lista')
  })

  it('after a conflict, "Recarregar e descartar minhas alterações" reads the list again and the form goes back to the server', async () => {
    // case 38
    const get = vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    vi.spyOn(purchaseService, 'updatePurchaseList').mockRejectedValue(new ApiError(409, 'PURCHASE_LIST_CHANGED', 'A lista foi alterada por outra pessoa.'))
    await mountView(EDIT)
    nameInput().value = 'Meu nome'
    nameInput().dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    await click(button('Salvar lista'))
    expect(document.body.textContent).toContain('A lista foi alterada por outra pessoa.')

    get.mockResolvedValue(purchaseListDetail({ name: 'Nome do servidor', updated_at: '2026-12-19T10:00:00.000Z' }))
    await click(button('Recarregar e descartar minhas alterações'))

    expect(nameInput().value).toBe('Nome do servidor')
    expect(document.body.textContent).not.toContain('A lista foi alterada por outra pessoa.')
  })

  it('shows the error of the name on its field and keeps what was typed', async () => {
    vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail())
    vi.spyOn(purchaseService, 'updatePurchaseList').mockRejectedValue(new ApiError(409, 'PURCHASE_LIST_NAME_TAKEN', 'Já existe uma lista com este nome.', { name: 'Já existe uma lista com este nome.' }))
    await mountView(EDIT)
    nameInput().value = 'Repetido'
    nameInput().dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()

    await click(button('Salvar lista'))

    expect(document.body.textContent).toContain('Já existe uma lista com este nome.')
    expect(nameInput().value).toBe('Repetido')
  })

  it('saving an empty new list shows the errors of the form without calling the API', async () => {
    const create = vi.spyOn(purchaseService, 'createPurchaseList')
    await mountView('/compras/listas/nova')

    await click(button('Salvar lista'))

    expect(create).not.toHaveBeenCalled()
    expect(document.body.textContent).toContain('Informe o nome da lista, com 2 a 120 caracteres.')
    expect(document.body.textContent).toContain('Escolha ao menos um dia da semana.')
    expect(document.body.textContent).toContain('Inclua ao menos um insumo.')
  })

  it('takes the "Inclua ao menos um insumo." error away when an item is added', async () => {
    vi.spyOn(purchaseService, 'listPurchaseItemOptions').mockResolvedValue([option()])
    await mountView('/compras/listas/nova')
    await click(button('Salvar lista'))
    expect(document.body.textContent).toContain('Inclua ao menos um insumo.')

    await pickFromSearch('milho')

    expect(document.body.textContent).not.toContain('Inclua ao menos um insumo.')
  })

  it('shows "Lista de compra não encontrada" when the edit form opens a list that does not exist', async () => {
    // case 39
    vi.spyOn(purchaseService, 'getPurchaseList').mockRejectedValue(new ApiError(404, 'PURCHASE_LIST_NOT_FOUND', 'Não encontrada.'))
    await mountView(EDIT)

    expect(document.body.textContent).toContain('Lista de compra não encontrada')
    expect(document.querySelector('form')).toBeNull()
  })

  it('shows the message of the server with "Tentar novamente" on another error', async () => {
    vi.spyOn(purchaseService, 'getPurchaseList').mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Erro inesperado.'))
    await mountView(EDIT)

    expect(document.body.textContent).toContain('Erro inesperado.')
    expect(button('Tentar novamente')).toBeDefined()
  })
})
