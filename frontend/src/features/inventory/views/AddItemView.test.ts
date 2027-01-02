import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { ApiError } from '@/shared/api/errors'

import NewItemSuppliersSection from '../components/NewItemSuppliersSection.vue'
import { inventoryService } from '../service'
import type { GroupDetail, Item, SupplierOption } from '../types'
import AddItemView from './AddItemView.vue'

const SECOS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Secos' }
const GROUP_A = { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Mercearia', is_system: false }
const GROUP_B = { id: '5a1e2d3c-4b5a-4c6d-8e7f-1a2b3c4d5e6f', name: 'Carnes', is_system: false }

function detail(group: typeof GROUP_A, categories: GroupDetail['categories'] = []): GroupDetail {
  return {
    ...group,
    counts_in_cmv: true,
    category_count: categories.length,
    item_count: 0,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    categories,
  }
}

const SECOS_LINKED = { ...SECOS, is_active: true, item_count: 0 }

let wrapper: VueWrapper | undefined
let router: Router

async function mountView(role: 'admin' | 'stockist' = 'stockist', path = '/estoque/insumos/novo') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
      { path: '/estoque/insumos/novo', name: 'estoque-insumo-novo', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
      { path: '/estoque/grupos', name: 'estoque-grupos', component: { render: () => null } },
      { path: '/estoque/grupos/:groupId', name: 'estoque-grupo', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(AddItemView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const select = (placeholder: string) =>
  wrapper!.findAllComponents(BaseSelect).find((component) => component.props('placeholder') === placeholder)!

// The category select has no placeholder: it is the one inside the category field
const categorySelect = () => wrapper!.get('[data-field="categoryId"]').findComponent(BaseSelect)

async function fillValidForm() {
  const name = wrapper!.get('input[name="name"]')
  await name.setValue('Milho em conserva')
  select('Escolha o grupo').vm.$emit('update:modelValue', GROUP_A.id)
  await flushPromises()
  categorySelect().vm.$emit('update:modelValue', SECOS.id)
  select('Escolha a unidade').vm.$emit('update:modelValue', 'kg')
  await flushPromises()
  for (const [field, text] of [
    ['initialQuantity', '0'],
    ['minStock', '5'],
    ['maxStock', '30'],
  ] as const) {
    const input = wrapper!.get(`input[name="${field}"]`)
    await input.trigger('focus')
    ;(input.element as HTMLInputElement).value = text
    await input.trigger('input')
    await flushPromises()
  }
}

async function submit() {
  await wrapper!.get('form').trigger('submit')
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(inventoryService, 'listGroupOptions').mockResolvedValue([GROUP_A, GROUP_B])
  vi.spyOn(inventoryService, 'getGroup').mockImplementation(async (id) =>
    id === GROUP_A.id ? detail(GROUP_A, [SECOS_LINKED]) : detail(GROUP_B),
  )
  vi.spyOn(inventoryService, 'findSimilarItems').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  history.replaceState(null, '')
  vi.restoreAllMocks()
})

describe('AddItemView', () => {
  it('renders the header and the sections, with no valuation rule', async () => {
    // case 39; Inventory 10: the rule cards left the registration (ADR-001)
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Criar Novo Insumo')
    const text = wrapper!.text()
    for (const part of [
      'Voltar para Estoque',
      'Preencha as informações técnicas para o controle de estoque.',
      'Dados do Insumo',
      'Estoque & Valoração',
      'Como este insumo é comprado?',
      'Salvar Insumo',
    ]) {
      expect(text).toContain(part)
    }
    expect(wrapper!.find('[data-field="valuationMethod"]').exists()).toBe(false)
  })

  it('starts with the name of the address, once', async () => {
    // Verification of the recipe import, finding 9: "Cadastrar insumo" beside a missing item
    vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Pinoli' } as Item)
    const name = () => (wrapper!.get('input[name="name"]').element as HTMLInputElement).value
    await mountView('stockist', '/estoque/insumos/novo?nome=%20Pinoli%20')
    expect(name()).toBe('Pinoli')

    await fillValidForm()
    await submit()
    ;[...document.querySelectorAll<HTMLElement>('[role="alertdialog"] button')].find((node) => node.textContent?.trim() === 'Cadastrar outro')!.click()
    await flushPromises()
    expect(name()).toBe('')
  })

  it('shows the errors of an empty submit and focuses the name', async () => {
    // case 40
    await mountView()

    await submit()

    expect(wrapper!.get('[data-field="name"]').text()).toContain('Informe o nome do insumo.')
    expect(wrapper!.get('[data-field="groupId"]').text()).toContain('Escolha o grupo.')
    // The category is optional (Inventory 49 · case 09)
    expect(wrapper!.get('[data-field="categoryId"]').text()).not.toContain('Escolha a categoria.')
    expect(wrapper!.get('[data-field="unit"]').text()).toContain('Escolha a unidade de medida.')
    expect(document.activeElement?.getAttribute('name')).toBe('name')
  })

  it('opens "Insumo cadastrado" after a valid submit', async () => {
    // case 41
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()

    await submit()

    expect(create).toHaveBeenCalled()
    const dialog = document.querySelector('[role="alertdialog"]')
    expect(dialog?.textContent).toContain('Insumo cadastrado')
    expect(dialog?.textContent).toContain('Milho em conserva foi cadastrado. Deseja cadastrar outro?')
  })

  it('starts the correction factor at 1,00 and sends the typed one', async () => {
    // Inventory 13 · case 17
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    const factor = wrapper!.get('input[name="correctionFactor"]')
    expect((factor.element as HTMLInputElement).value).toBe('1,00')

    await factor.trigger('focus')
    ;(factor.element as HTMLInputElement).value = '1,15'
    await factor.trigger('input')
    await flushPromises()
    await submit()

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ correction_factor: '1.15' }))
  })

  it('sends is_resale when the box is checked', async () => {
    // Inventory 25 · case 09
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()

    await wrapper!.get('[data-field="isResale"] input[type="checkbox"]').setValue(true)
    await flushPromises()
    await submit()

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ is_resale: true }))
  })

  it('starts over on "Cadastrar outro"', async () => {
    // case 42
    vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    await submit()

    ;[...document.querySelectorAll<HTMLElement>('[role="alertdialog"] button')].find((b) => b.textContent?.includes('Cadastrar outro'))!.click()
    await flushPromises()

    expect((wrapper!.get('input[name="name"]').element as HTMLInputElement).value).toBe('')
    expect(select('Escolha a unidade').props('modelValue')).toBeNull()
    expect(wrapper!.findAll('[data-part="package-row"]')).toHaveLength(0)
    expect(document.activeElement?.getAttribute('name')).toBe('name')
  })

  it('goes back to the overview with the notice on "Não"', async () => {
    // case 43
    vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    await submit()

    ;[...document.querySelectorAll<HTMLElement>('[role="alertdialog"] button')].find((b) => b.textContent?.includes('Voltar para a lista'))!.click()
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(router.currentRoute.value.name).toBe('estoque-visao-geral')
    expect(router.options.history.state.inventoryNotice).toBe('Milho em conserva foi cadastrado.')
  })

  it('sends group_id and the chosen category', async () => {
    // Inventory 49 · case 22
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    await submit()

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ group_id: GROUP_A.id, category_id: SECOS.id }))
  })

  it('sends category_id null when the category is left out', async () => {
    // Inventory 49 · case 22/23: "Sem categoria" is a valid choice
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    categorySelect().vm.$emit('update:modelValue', null)
    await flushPromises()
    await submit()

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ group_id: GROUP_A.id, category_id: null }))
  })

  it('keeps the category disabled until a group is chosen', async () => {
    // Inventory 49 · case 23
    await mountView()

    expect(categorySelect().props('disabled')).toBe(true)
    expect(wrapper!.get('[data-field="categoryId"]').text()).toContain('Opcional')
    select('Escolha o grupo').vm.$emit('update:modelValue', GROUP_A.id)
    await flushPromises()
    expect(categorySelect().props('disabled')).toBe(false)
    expect(categorySelect().props('options').map((option: { label: string }) => option.label)).toEqual(['Sem categoria', 'Secos'])
  })

  it('clears a category that does not belong to the new group and tells so', async () => {
    // Inventory 49 · case 24
    await mountView()
    await fillValidForm()
    expect(categorySelect().props('modelValue')).toBe(SECOS.id)

    select('Escolha o grupo').vm.$emit('update:modelValue', GROUP_B.id)
    await flushPromises()

    expect(categorySelect().props('modelValue')).toBeNull()
    expect(wrapper!.get('[data-part="category-cleared"]').text()).toBe('A categoria foi removida: não pertence ao novo grupo.')
  })

  it('chooses the only group by itself', async () => {
    // Inventory 49 · case 25
    vi.mocked(inventoryService.listGroupOptions).mockResolvedValue([GROUP_A])
    await mountView()

    expect(select('Escolha o grupo').props('modelValue')).toBe(GROUP_A.id)
    expect(categorySelect().props('disabled')).toBe(false)
  })

  it('points the admin to the group when it has no category, and only names the screen to the stockist', async () => {
    // Inventory 49 · case 26
    await mountView('admin')
    select('Escolha o grupo').vm.$emit('update:modelValue', GROUP_B.id)
    await flushPromises()

    const note = wrapper!.get('[data-part="no-categories"]')
    expect(note.text()).toBe('Este grupo não tem categorias. Cadastre-as em Grupos.')
    expect(note.find('a').exists()).toBe(true)
    wrapper!.unmount()
    document.body.innerHTML = ''

    await mountView('stockist')
    select('Escolha o grupo').vm.$emit('update:modelValue', GROUP_B.id)
    await flushPromises()
    expect(wrapper!.get('[data-part="no-categories"]').find('a').exists()).toBe(false)
  })

  it('blocks the form when the company has no group', async () => {
    // Inventory 49 · case 27
    vi.mocked(inventoryService.listGroupOptions).mockResolvedValue([])
    await mountView('admin')

    const alert = wrapper!.get('[data-part="no-groups"]')
    expect(alert.text()).toContain('Cadastre um grupo para criar insumos.')
    expect(alert.text()).toContain('Ir para Grupos')
    expect(wrapper!.findAll('button').find((button) => button.text() === 'Salvar Insumo')!.attributes()).toHaveProperty('disabled')
    wrapper!.unmount()
    document.body.innerHTML = ''

    await mountView('stockist')
    expect(wrapper!.get('[data-part="no-groups"]').text()).toContain('Peça a um administrador para cadastrar um grupo.')
    expect(wrapper!.get('[data-part="no-groups"]').text()).not.toContain('Ir para Grupos')
  })
})

describe('AddItemView · suppliers (Inventory 59)', () => {
  const A: SupplierOption = { id: '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b', name: 'Hortifrúti São José', is_active: true, primary_vendor: { name: 'Rafael Souza' } }
  const B: SupplierOption = { id: '7a2d1c63-2d3e-4f40-9b5c-6d7e8f9a0b1c', name: 'Laticínios Boa Vista', is_active: true, primary_vendor: null }
  const sectionVm = () => wrapper!.findComponent(NewItemSuppliersSection)

  async function addSupplier(option: SupplierOption, price: string | null = null) {
    sectionVm().vm.$emit('add', option)
    await flushPromises()
    if (price) sectionVm().vm.$emit('price', option.id, price)
    await flushPromises()
  }

  it('33: registers without suppliers with the body of today', async () => {
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    await submit()
    expect(create.mock.calls[0]![0]).not.toHaveProperty('suppliers')
  })

  it('34: registers with two suppliers and their prices', async () => {
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    await addSupplier(A, '24.5000')
    await addSupplier(B)
    await submit()
    expect(create.mock.calls[0]![0].suppliers).toEqual([
      { supplier_id: A.id, price: '24.5000' },
      { supplier_id: B.id, price: null },
    ])
  })

  it('35: an inactive supplier lands on its row, with the focus there and no success dialog', async () => {
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(
      new ApiError(409, 'SUPPLIER_INACTIVE', 'Este fornecedor está inativo. Reative-o antes de continuar.', {
        'suppliers.1.supplier_id': 'Este fornecedor está inativo. Reative-o antes de continuar.',
      }),
    )
    await mountView()
    await fillValidForm()
    await addSupplier(A)
    await addSupplier(B)
    await submit()
    expect(wrapper!.get('[data-part="supplier-row-error"]').text()).toContain('Este fornecedor está inativo')
    expect(document.querySelector('[role="alertdialog"]')).toBeNull()
    expect(wrapper!.findAll('[data-part="new-supplier-line"]')[1]!.element.contains(document.activeElement)).toBe(true)
  })

  it('36: changing the unit clears the typed prices, keeps the suppliers and says so', async () => {
    await mountView()
    await fillValidForm()
    await addSupplier(A, '24.5000')
    select('Escolha a unidade').vm.$emit('update:modelValue', 'l')
    await flushPromises()
    expect(sectionVm().props('rows')).toEqual([expect.objectContaining({ supplierId: A.id, price: null })])
    expect(wrapper!.get('[data-part="unit-changed"]').text()).toContain('A unidade mudou')
  })

  it('37: kg to g also clears the prices', async () => {
    await mountView()
    await fillValidForm()
    await addSupplier(A, '24.5000')
    select('Escolha a unidade').vm.$emit('update:modelValue', 'g')
    await flushPromises()
    expect(sectionVm().props('rows')[0]!.price).toBeNull()
  })

  it('38: "Cadastrar outro" empties the section', async () => {
    vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    await addSupplier(A)
    await submit()
    ;[...document.querySelectorAll<HTMLElement>('[role="alertdialog"] button')].find((b) => b.textContent?.includes('Cadastrar outro'))!.click()
    await flushPromises()
    expect(sectionVm().props('rows')).toEqual([])
  })

  it('39: a price of zero is not sent, and the focus goes to its row', async () => {
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ name: 'Milho em conserva' } as Item)
    await mountView()
    await fillValidForm()
    await addSupplier(A, '0')
    await submit()
    expect(create).not.toHaveBeenCalled()
    expect(wrapper!.text()).toContain('Informe um preço maior que zero.')
    expect(document.activeElement?.getAttribute('name')).toBe('suppliers[0].price')
  })

  it('40: a failed supplier search shows the message', async () => {
    vi.spyOn(inventoryService, 'searchSuppliers').mockRejectedValue(new Error('x'))
    await mountView()
    const input = wrapper!.get('[data-field="suppliers"] input[role="combobox"]')
    ;(input.element as HTMLInputElement).focus()
    ;(input.element as HTMLInputElement).value = 'hort'
    await input.trigger('input')
    await new Promise((resolve) => setTimeout(resolve, 400))
    await flushPromises()
    expect(document.body.textContent).toContain('Não foi possível buscar os fornecedores.')
  })
})
