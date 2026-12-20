import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { supplierService } from '../service'
import type { Supplier } from '../types'
import SupplierEditView from './SupplierEditView.vue'

const ID = '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f'
const SUPPLIER: Supplier = {
  id: ID,
  name: 'Distribuidora Alvorada',
  description: null,
  is_active: true,
  vendors: [
    { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f60', name: 'Mariana Souza', phone: '11987654321', is_primary: true },
    { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f61', name: 'Renata Faria', phone: '11974560011', is_primary: false },
  ],
  item_count: 4,
  created_at: '2026-09-03T10:00:00.000Z',
  updated_at: '2026-12-15T14:03:11.204Z',
}

let wrapper: VueWrapper | undefined
let router: Router

async function mountView(supplier: Supplier | Error = SUPPLIER) {
  const get = vi.spyOn(supplierService, 'getSupplier')
  if (supplier instanceof Error) get.mockRejectedValue(supplier)
  else get.mockResolvedValue(supplier)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras/fornecedores', name: 'compras-fornecedores', component: { render: () => null } },
      { path: '/compras/fornecedores/:supplierId', name: 'compras-fornecedor', component: SupplierEditView, props: true },
    ],
  })
  await router.push(`/compras/fornecedores/${ID}`)
  wrapper = mount(
    defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) }),
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
  return get
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(supplierService, 'listSupplierItems').mockResolvedValue({
    data: [],
    meta: { page: 1, page_size: 10, total_items: 0, total_pages: 0 },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
  history.replaceState({}, '')
})

const button = (text: string) => wrapper!.findAll('button').find((b) => b.text() === text)
const dialogButton = (text: string) =>
  Array.from(document.body.querySelectorAll('[role="alertdialog"] button, [role="dialog"] button')).find((b) => b.textContent?.trim() === text) as HTMLElement | undefined
const nameInput = () => wrapper!.get('input[name="name"]')

async function type(value: string): Promise<void> {
  await nameInput().setValue(value)
  await nameInput().trigger('blur')
}

describe('SupplierEditView (Purchasing 03 §9.4)', () => {
  it('shows the name, the badge and the dates after loading', async () => {
    // case 27
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Distribuidora Alvorada')
    expect(wrapper!.get('header').text()).toContain('Ativo')
    expect(wrapper!.text()).toContain('Cadastrado em 03/09/2026 · Atualizado em 15/12/2026')
  })

  it('shows the "Inativo" badge for an inactive supplier', async () => {
    // case 28
    await mountView({ ...SUPPLIER, is_active: false })

    expect(wrapper!.get('header').text()).toContain('Inativo')
  })

  it('shows "Fornecedor não encontrado" with a way back to the list', async () => {
    // case 29
    await mountView(new ApiError(404, 'SUPPLIER_NOT_FOUND', 'Fornecedor não encontrado.'))

    expect(wrapper!.text()).toContain('Fornecedor não encontrado')
    await button('Voltar para Fornecedores')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-fornecedores')
  })

  it('shows the load error with "Tentar novamente"', async () => {
    // case 30
    const get = await mountView(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão com o servidor.'))
    expect(wrapper!.text()).toContain('Sem conexão com o servidor.')

    get.mockResolvedValue(SUPPLIER)
    await button('Tentar novamente')!.trigger('click')
    await flushPromises()

    expect(wrapper!.get('h1').text()).toBe('Distribuidora Alvorada')
  })

  it('saves once with only what changed and shows "Alterações salvas."', async () => {
    // case 31
    await mountView()
    const update = vi.spyOn(supplierService, 'updateSupplier').mockResolvedValue({ ...SUPPLIER, name: 'Alvorada Nova', updated_at: '2026-12-18T10:00:00.000Z' })
    await type('Alvorada Nova')

    await button('Salvar alterações')!.trigger('click')
    await flushPromises()

    expect(update).toHaveBeenCalledTimes(1)
    expect(update).toHaveBeenCalledWith(ID, { expected_updated_at: SUPPLIER.updated_at, name: 'Alvorada Nova' })
    expect(wrapper!.text()).toContain('Alterações salvas.')
    expect(wrapper!.get('h1').text()).toBe('Alvorada Nova')
    expect(wrapper!.text()).toContain('Atualizado em 18/12/2026')
    expect(wrapper!.text()).toContain('Nenhuma alteração para salvar')
  })

  it('asks before inactivating: "Cancelar" does not save, "Inativar e salvar" saves is_active false', async () => {
    // case 32
    await mountView()
    const update = vi.spyOn(supplierService, 'updateSupplier').mockResolvedValue({ ...SUPPLIER, is_active: false })
    await wrapper!.findAll('[role="radio"]').find((radio) => radio.text() === 'Inativo')!.trigger('click')

    await button('Salvar alterações')!.trigger('click')
    await flushPromises()
    expect(document.body.textContent).toContain('Inativar Distribuidora Alvorada?')
    dialogButton('Cancelar')!.click()
    await flushPromises()
    expect(update).not.toHaveBeenCalled()

    await button('Salvar alterações')!.trigger('click')
    await flushPromises()
    dialogButton('Inativar e salvar')!.click()
    await flushPromises()
    expect(update).toHaveBeenCalledWith(ID, { expected_updated_at: SUPPLIER.updated_at, is_active: false })
  })

  it('confirms before discarding and restores the saved values', async () => {
    // case 33
    await mountView()
    await type('Outro nome')

    await button('Descartar alterações')!.trigger('click')
    await flushPromises()
    expect(document.body.textContent).toContain('Descartar as alterações?')
    dialogButton('Descartar')!.click()
    await flushPromises()

    expect((nameInput().element as HTMLInputElement).value).toBe('Distribuidora Alvorada')
    expect(wrapper!.text()).toContain('Nenhuma alteração para salvar')
  })

  it('asks "Sair sem salvar?" with changes and does not ask after saving', async () => {
    // case 34
    await mountView()
    await type('Outro nome')

    await router.push('/compras/fornecedores')
    await flushPromises()
    expect(document.body.textContent).toContain('Sair sem salvar?')
    dialogButton('Continuar editando')!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-fornecedor')

    vi.spyOn(supplierService, 'updateSupplier').mockResolvedValue({ ...SUPPLIER, name: 'Outro nome' })
    await button('Salvar alterações')!.trigger('click')
    await flushPromises()
    await router.push('/compras/fornecedores')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-fornecedores')
  })

  it('shows the notice of the registration once when it opens coming from the Cadastrar', async () => {
    // case 35
    history.replaceState({ created: true }, '')

    await mountView()

    expect(wrapper!.text()).toContain('Fornecedor cadastrado. Agora vincule os insumos e informe o preço de cada um.')
    expect(history.state.created).toBeUndefined()
  })

  it('keeps what was typed on SUPPLIER_CHANGED and, on "Recarregar...", restores the new version', async () => {
    // case 36
    const get = await mountView()
    await type('Meu nome novo')
    vi.spyOn(supplierService, 'updateSupplier').mockRejectedValue(
      new ApiError(409, 'SUPPLIER_CHANGED', 'Este fornecedor foi alterado por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças.'),
    )

    await button('Salvar alterações')!.trigger('click')
    await flushPromises()
    expect(wrapper!.text()).toContain('foi alterado por outra pessoa')
    expect((nameInput().element as HTMLInputElement).value).toBe('Meu nome novo')

    get.mockResolvedValue({ ...SUPPLIER, name: 'Nome de outra pessoa', updated_at: '2026-12-18T09:00:00.000Z' })
    await button('Recarregar e descartar minhas alterações')!.trigger('click')
    await flushPromises()

    expect((nameInput().element as HTMLInputElement).value).toBe('Nome de outra pessoa')
    expect(wrapper!.text()).not.toContain('foi alterado por outra pessoa')
  })

  it('sends the updated_at of the last read, and the new one after a save', async () => {
    // case 37
    await mountView()
    const update = vi
      .spyOn(supplierService, 'updateSupplier')
      .mockResolvedValueOnce({ ...SUPPLIER, name: 'Primeiro', updated_at: '2026-12-18T10:00:00.000Z' })
      .mockResolvedValueOnce({ ...SUPPLIER, name: 'Segundo', updated_at: '2026-12-18T11:00:00.000Z' })

    await type('Primeiro')
    await button('Salvar alterações')!.trigger('click')
    await flushPromises()
    await type('Segundo')
    await button('Salvar alterações')!.trigger('click')
    await flushPromises()

    expect(update.mock.calls[0]![1].expected_updated_at).toBe(SUPPLIER.updated_at)
    expect(update.mock.calls[1]![1].expected_updated_at).toBe('2026-12-18T10:00:00.000Z')
  })
})
