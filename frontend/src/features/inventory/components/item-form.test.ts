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

  it('marks the SKU as optional, like the description', async () => {
    // Revision 3
    await mountForm()

    expect(wrapper!.get('[data-field="sku"] label').text()).toBe('SKU / código interno (opcional)')
  })

  it.each([
    ['admin', 'Nova categoria'],
    ['stockist', undefined],
  ] as const)('puts "Nova categoria" at the end of the category list (%s)', async (role, label) => {
    // Revision 3: inside the select, which takes the whole width
    await mountForm(role)

    expect(select('Escolha a categoria').props('action')?.label).toBe(label)
    // The only button left in the field is the select trigger
    expect(wrapper!.get('[data-field="categoryId"]').findAll('button').map((b) => b.attributes('role'))).toEqual(['combobox'])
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

    select('Escolha a categoria').vm.$emit('action')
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
  it('has no valuation method to choose', async () => {
    // Inventory 10 · case 01 (ADR-001)
    await mountForm()

    expect(wrapper!.find('[data-field="valuationMethod"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Método de valoração')
  })

  it('puts the initial stock and the cost on one line, the range below', async () => {
    // Revision 4: stock before cost, so the cost is already enabled when reached
    await mountForm()

    const order = [...wrapper!.element.querySelectorAll('[data-field]')].map((el) => el.getAttribute('data-field'))
    const start = order.indexOf('initialQuantity')
    expect(order.slice(start, start + 5)).toEqual([
      'initialQuantity',
      'initialUnit',
      'initialCost',
      'minStock',
      'maxStock',
    ])
    const fieldsIn = (part: string) =>
      [...wrapper!.get(`[data-part="${part}"]`).element.querySelectorAll('[data-field]')].map((el) => el.getAttribute('data-field'))
    expect(fieldsIn('stock-cost-row')).toEqual(['initialQuantity', 'initialUnit', 'initialCost'])
    // The cost input and the cost mode share one line
    const line = wrapper!.get('[data-part="cost-line"]')
    expect(line.find('input[name="initialCost"]').exists()).toBe(true)
    expect(line.find('[role="radiogroup"][aria-label="Forma do custo inicial"]').exists()).toBe(true)
  })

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

  it('blocks the stock, the cost and the range until the unit is chosen', async () => {
    // Revision 4: no quantity, cost, cost mode, minimum or maximum before the unit of measure
    await mountForm()

    const range = ['minStock', 'maxStock'].map((name) => () => wrapper!.get(`input[name="${name}"]`))
    for (const input of range) expect(input().attributes()).toHaveProperty('disabled')

    const costModes = () => wrapper!.findAll('[aria-label="Forma do custo inicial"] [role="radio"]')
    expect(wrapper!.get('input[name="initialQuantity"]').attributes()).toHaveProperty('disabled')
    expect(wrapper!.get('input[name="initialCost"]').attributes()).toHaveProperty('disabled')
    expect(costModes().every((radio) => radio.attributes('disabled') !== undefined)).toBe(true)
    expect(wrapper!.get('[data-part="stock-cost-row"]').text()).toContain('Escolha a unidade de medida para informar o estoque e o custo.')
    expect(wrapper!.get('[data-field="initialCost"]').text()).not.toContain('Informe o estoque inicial para registrar o custo.')

    await choose('Escolha a unidade', 'kg')

    expect(wrapper!.get('input[name="initialQuantity"]').attributes()).not.toHaveProperty('disabled')
    for (const input of range) expect(input().attributes()).not.toHaveProperty('disabled')
    expect(costModes().every((radio) => radio.attributes('disabled') === undefined)).toBe(true)
    expect(wrapper!.get('[data-part="stock-cost-row"]').text()).not.toContain('Escolha a unidade de medida')
  })

  it('hides the cost hint while the initial stock shows its error', async () => {
    // Revision 4: the hint beside the error read as the same message twice
    await mountForm()

    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper!.get('[data-field="initialQuantity"]').text()).toContain('Informe o estoque inicial. Use 0 se não houver.')
    expect(wrapper!.get('[data-field="initialCost"]').text()).not.toContain('Informe o estoque inicial para registrar o custo.')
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

  it('shows each new package without a number, only its name field', async () => {
    // Revision 6: no "1" beside the row and no number in the label
    await mountForm()
    await choose('Escolha a unidade', 'kg')

    await wrapper!.findAll('button').find((button) => button.text().includes('Adicionar embalagem'))!.trigger('click')
    await flushPromises()

    const row = wrapper!.get('[data-part="package-row"]')
    expect(row.get('[data-field="packages[0].name"] label').text()).toBe('Nome da embalagem')
    expect(row.findAll('span[aria-hidden="true"]').some((span) => span.text() === '1')).toBe(false)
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
    ['kg', ['1 kg = 1.000 g', '1 g = 1 g']],
    ['ml', ['1 L = 1.000 ml', '1 ml = 1 ml']],
    ['un', ['1 un = 1 un']],
  ])('shows the fixed conversions of %s', async (unit, conversions) => {
    // case 31 (revision 6: the drained weight hint left the section)
    await mountForm()
    await choose('Escolha a unidade', unit)

    const text = wrapper!.get('[data-part="fixed-conversions"]').text()
    for (const conversion of conversions) expect(text).toContain(conversion)
    expect(wrapper!.text()).not.toContain('peso drenado')
  })
})
