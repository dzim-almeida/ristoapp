import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { inventoryService } from '../service'
import type { Item } from '../types'
import AddItemView from './AddItemView.vue'

const SECOS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Secos' }

let wrapper: VueWrapper | undefined
let router: Router

async function mountView() {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'stockist' },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
      { path: '/estoque/insumos/novo', name: 'estoque-insumo-novo', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
    ],
  })
  await router.push('/estoque/insumos/novo')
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

async function fillValidForm() {
  const name = wrapper!.get('input[name="name"]')
  await name.setValue('Milho em conserva')
  select('Escolha a categoria').vm.$emit('update:modelValue', SECOS.id)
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
  vi.spyOn(inventoryService, 'listCategoryOptions').mockResolvedValue([SECOS])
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

  it('shows the errors of an empty submit and focuses the name', async () => {
    // case 40
    await mountView()

    await submit()

    expect(wrapper!.get('[data-field="name"]').text()).toContain('Informe o nome do insumo.')
    expect(wrapper!.get('[data-field="categoryId"]').text()).toContain('Escolha a categoria.')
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
})
