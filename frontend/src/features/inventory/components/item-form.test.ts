import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { inventoryService } from '../service'
import type { Category, SimilarItem } from '../types'
import AddItemView from '../views/AddItemView.vue'

const SECOS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Secos' }

let wrapper: VueWrapper | undefined

async function mountForm(role: Role = 'admin') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  const router = createRouter({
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
  return wrapper
}

const select = (placeholder: string) =>
  wrapper!.findAllComponents(BaseSelect).find((component) => component.props('placeholder') === placeholder)!

async function choose(placeholder: string, value: string) {
  select(placeholder).vm.$emit('update:modelValue', value)
  await flushPromises()
}

async function typeDecimal(name: string, text: string) {
  const input = wrapper!.get(`input[name="${name}"]`)
  await input.trigger('focus')
  ;(input.element as HTMLInputElement).value = text
  await input.trigger('input')
  await flushPromises()
}

async function typeText(name: string, text: string) {
  const input = wrapper!.get(`input[name="${name}"]`)
  await input.setValue(text)
  await input.trigger('blur')
  await flushPromises()
}

async function addPackage(name: string, factor: string) {
  await wrapper!.findAll('button').find((button) => button.text().includes('Adicionar embalagem'))!.trigger('click')
  await flushPromises()
  const index = wrapper!.findAll('[data-part="package-row"]').length - 1
  await typeText(`packages[${index}].name`, name)
  await typeDecimal(`packages[${index}].factorQuantity`, factor)
}

const saveButton = () => wrapper!.findAll('button').find((button) => button.text() === 'Salvar Insumo')!

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(inventoryService, 'listCategoryOptions').mockResolvedValue([SECOS])
  vi.spyOn(inventoryService, 'findSimilarItems').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

function similar(name: string, isExact: boolean, isActive = true): SimilarItem {
  return { id: crypto.randomUUID(), name, is_exact: isExact, is_active: isActive }
}

async function typeNameAndWait(name: string) {
  await typeText('name', name)
  await new Promise((resolve) => setTimeout(resolve, 350))
  await flushPromises()
}

describe('ItemDetailsSection', () => {
  it.each([
    [true, 'Já existe um insumo com este nome.'],
    [false, 'Já existe um insumo inativo com este nome. Reative-o em vez de cadastrar outro.'],
  ])('blocks an identical name (active: %s)', async (isActive, message) => {
    // case 17
    vi.mocked(inventoryService.findSimilarItems).mockResolvedValue([similar('Mussarela', true, isActive)])
    await mountForm()

    await typeNameAndWait('mussarela')

    expect(wrapper!.get('[data-field="name"]').text()).toContain(message)
    expect(saveButton().attributes()).toHaveProperty('disabled')
  })

  it('warns about similar names without blocking', async () => {
    // case 18
    vi.mocked(inventoryService.findSimilarItems).mockResolvedValue([similar('Mussarela', false), similar('Muzzarela', false, false)])
    await mountForm()

    await typeNameAndWait('Muçarela')

    const notice = wrapper!.get('[data-field="name"]').text()
    expect(notice).toContain('Encontramos insumos com nome parecido:')
    expect(notice).toContain('Mussarela')
    expect(notice).toContain('Muzzarela (inativo)')
    expect(saveButton().attributes()).not.toHaveProperty('disabled')
  })

  it('links each similar name to its detail in a new tab', async () => {
    // Inventory 08 case 43
    const found = similar('Mussarela', false)
    vi.mocked(inventoryService.findSimilarItems).mockResolvedValue([found])
    await mountForm()

    await typeNameAndWait('Muçarela')

    const link = wrapper!.get('[data-field="name"] a')
    expect(link.text()).toContain('Ver insumo')
    expect(link.attributes()).toMatchObject({
      href: `/estoque/insumos/${found.id}`,
      target: '_blank',
      rel: 'noopener noreferrer',
    })
  })

  it('lets an admin create a category that becomes the chosen one', async () => {
    // case 19
    const created: Category = {
      id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72',
      name: 'Congelados',
      is_active: true,
      item_count: 0,
      created_at: '2026-10-08T10:00:00Z',
      updated_at: '2026-10-08T10:00:00Z',
    }
    vi.spyOn(inventoryService, 'createCategory').mockResolvedValue(created)
    vi.mocked(inventoryService.listCategoryOptions).mockResolvedValue([SECOS, { id: created.id, name: created.name }])
    await mountForm()

    await wrapper!.get('[data-field="categoryId"]').findAll('button').find((b) => b.text().includes('Nova categoria'))!.trigger('click')
    await flushPromises()
    const input = document.querySelector<HTMLInputElement>('[role="dialog"] input[name="name"]')!
    input.value = 'Congelados'
    input.dispatchEvent(new Event('input'))
    document.querySelector<HTMLFormElement>('[role="dialog"] form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()

    expect(select('Escolha a categoria').props('modelValue')).toBe(created.id)
  })

  it.each([
    ['admin', ['Usar categorias sugeridas', 'Nova categoria'], undefined],
    ['stockist', [], 'Nenhuma categoria ativa. Peça a um administrador para cadastrar.'],
  ] as const)('handles a company without categories (%s)', async (role, buttons, guidance) => {
    // case 20
    vi.mocked(inventoryService.listCategoryOptions).mockResolvedValue([])
    await mountForm(role)

    const field = wrapper!.get('[data-field="categoryId"]')
    for (const label of buttons) expect(field.findAll('button').some((b) => b.text().includes(label))).toBe(true)
    if (guidance) expect(field.text()).toContain(guidance)
    expect(saveButton().attributes()).toHaveProperty('disabled')
  })
})

describe('ItemStockSection and packages', () => {
  it('moves the package units to the new quantity', async () => {
    // case 21
    await mountForm()
    await choose('Escolha a unidade', 'kg')
    await addPackage('Saco', '5')

    await choose('Escolha a unidade', 'l')

    expect(select('—').props('modelValue')).toBe('l')
    expect((wrapper!.get('input[name="packages[0].factorQuantity"]').element as HTMLInputElement).value).toBe('5')
    expect(wrapper!.get('[data-field="minStock"]').text()).toContain('Estoque mínimo (L)')
  })

  it('offers the units of the quantity and the named packages for the initial stock', async () => {
    // case 22
    await mountForm()
    await choose('Escolha a unidade', 'kg')
    await addPackage('Lata', '1,2')
    await addPackage('Caixa', '14,4')

    const labels = select('Unidade').props('options').map((option: { label: string }) => option.label)

    expect(labels).toEqual(['kg', 'g', 'Lata', 'Caixa'])
  })

  it('returns to the unit of measure when the chosen package is removed', async () => {
    // case 23
    await mountForm()
    await choose('Escolha a unidade', 'kg')
    await addPackage('Lata', '1,2')
    await choose('Unidade', 'package:0')

    await wrapper!.get('button[aria-label="Remover embalagem Lata"]').trigger('click')
    await flushPromises()

    expect(select('Unidade').props('modelValue')).toBe('unit:kg')
  })

  it('previews the initial stock in the base unit', async () => {
    // case 24
    await mountForm()
    await choose('Escolha a unidade', 'kg')
    await addPackage('Lata', '1,2')
    await choose('Unidade', 'package:0')

    await typeDecimal('initialQuantity', '10')

    expect(wrapper!.get('[data-part="package-preview"]').text()).toBe('= 1.200 g no estoque')
    expect(wrapper!.get('[data-part="stock-preview"]').text()).toBe('= 12.000 g no estoque')
  })

  it('disables the cost without stock', async () => {
    // case 25
    await mountForm()
    await choose('Escolha a unidade', 'kg')

    await typeDecimal('initialQuantity', '0')

    expect(wrapper!.get('input[name="initialCost"]').attributes()).toHaveProperty('disabled')
    expect(wrapper!.get('[data-field="initialCost"]').text()).toContain('Informe o estoque inicial para registrar o custo.')
  })

  it('computes the total of a unit price as the API', async () => {
    // case 26
    await mountForm()
    await choose('Escolha a unidade', 'kg')
    await typeDecimal('initialQuantity', '1,537')
    wrapper!.findAll('[role="radio"]').find((radio) => radio.text() === 'Preço por kg')!.trigger('click')
    await flushPromises()

    await typeDecimal('initialCost', '45')

    expect(wrapper!.get('[data-part="total-preview"]').text()).toBe('Valor total: R$ 69,17')
  })

  it('clears the cost when the cost form changes', async () => {
    // case 27
    await mountForm()
    await choose('Escolha a unidade', 'kg')
    await typeDecimal('initialQuantity', '10')
    await typeDecimal('initialCost', '129')

    await wrapper!.findAll('[role="radio"]').find((radio) => radio.text() === 'Preço por kg')!.trigger('click')
    await flushPromises()

    expect((wrapper!.get('input[name="initialCost"]').element as HTMLInputElement).value).toBe('')
  })

  it('labels the range with the unit', async () => {
    // case 28
    await mountForm()
    await choose('Escolha a unidade', 'kg')

    expect(wrapper!.get('[data-field="minStock"]').text()).toContain('Estoque mínimo (kg)')
    expect(wrapper!.get('[data-field="maxStock"]').text()).toContain('Estoque máximo (kg)')
  })

  it('waits for the unit before the packages', async () => {
    // case 29
    await mountForm()

    expect(wrapper!.get('[data-field="packages"]').text()).toContain('Escolha a unidade de medida para cadastrar embalagens.')
    expect(select('Unidade').props('disabled')).toBe(true)
  })

  it('moves the focus when packages are added and removed, up to 20', async () => {
    // case 30
    await mountForm()
    await choose('Escolha a unidade', 'kg')
    const add = () => wrapper!.findAll('button').find((button) => button.text().includes('Adicionar embalagem'))!

    await add().trigger('click')
    await flushPromises()
    expect(document.activeElement?.getAttribute('name')).toBe('packages[0].name')
    await add().trigger('click')
    await flushPromises()
    // A row without a name is told apart by its number
    expect(wrapper!.findAll('button[aria-label^="Remover embalagem"]').map((button) => button.attributes('aria-label'))).toEqual([
      'Remover embalagem 1',
      'Remover embalagem 2',
    ])
    await wrapper!.findAll('button[aria-label^="Remover embalagem"]')[1]!.trigger('click')
    await flushPromises()
    expect(document.activeElement?.getAttribute('name')).toBe('packages[0].name')

    for (let index = 1; index < 20; index += 1) {
      await add().trigger('click')
      await flushPromises()
    }
    expect(add().attributes()).toHaveProperty('disabled')
  }, 15_000) // 20 rows are mounted one by one: slow on a busy machine

  it.each([
    ['kg', ['1 kg = 1.000 g', '1 g = 1 g'], true],
    ['ml', ['1 L = 1.000 ml', '1 ml = 1 ml'], true],
    ['un', ['1 un = 1 un'], false],
  ])('shows the fixed conversions of %s', async (unit, conversions, drained) => {
    // case 31
    await mountForm()
    await choose('Escolha a unidade', unit)

    const text = wrapper!.get('[data-part="fixed-conversions"]').text()
    for (const conversion of conversions) expect(text).toContain(conversion)
    expect(wrapper!.find('[data-part="drained-hint"]').exists()).toBe(drained)
  })
})
