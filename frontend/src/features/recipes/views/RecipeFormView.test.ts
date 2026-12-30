import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { recipeKeys } from '../constants'
import { takeNotice } from '../composables/useRecipeNavigation'
import { recipesService } from '../service'
import type { ConservationModeOption, ItemOption, Recipe, RecipeCosting, SingleDishPreview } from '../types'
import RecipeFormView from './RecipeFormView.vue'

const PRATOS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Pratos Principais' }
const RECIPE_ID = '11111111-1111-4111-8111-111111111111'
const ARROZ_ID = '3fa85f64-5717-4562-b3fc-2c963f66afa6'
const VINHO_ID = '65fe7946-bb26-4a36-9c59-322acdeb072b'

const REFRIGERADO: ConservationModeOption = {
  id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41',
  name: 'Refrigerado',
  temperature_range: 'até 4 °C',
  default_shelf_life: { value: 3, unit: 'days', hours: 72 },
  max_shelf_life: { value: 5, unit: 'days', hours: 120 },
}
const QUENTE: ConservationModeOption = {
  id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d43',
  name: 'Quente',
  temperature_range: 'acima de 60 °C',
  default_shelf_life: { value: 4, unit: 'hours', hours: 4 },
  max_shelf_life: { value: 6, unit: 'hours', hours: 6 },
}

const ARROZ: ItemOption = {
  id: ARROZ_ID,
  name: 'Arroz Arbóreo Tipo 00',
  category: { name: 'Secos' },
  unit: 'kg',
  kind: 'raw',
  correction_factor: '1.00',
  stock_level: 'critical',
  is_active: true,
}

const line = (id: string, name: string, position: number) => ({
  id: `2222222${position}-2222-4222-8222-222222222222`,
  position,
  inventory_item: { id, name, kind: 'raw' as const, unit: 'kg' as const, is_active: true, stock_level: 'ideal' as const, sub_recipe_id: null },
  unit: 'kg' as const,
  gross_quantity: '0.120',
  net_quantity: '0.120',
  correction_factor: '1.0000',
  cost: '1.48',
  missing_cost: false,
})

const RECIPE: Recipe = {
  id: RECIPE_ID,
  code: 'REC-004',
  recipe_type: 'final_dish',
  name: 'Risoto de Cogumelos Trufado',
  category: { ...PRATOS, is_active: true },
  is_active: true,
  serving_container: 'Bowl Porcelana 500ml',
  description: null,
  yield_quantity: '0.350',
  yield_unit: 'kg',
  portions: 1,
  prep_time_minutes: 35,
  inventory_item: null,
  items: [line(ARROZ_ID, 'Arroz Arbóreo Tipo 00', 1), line(VINHO_ID, 'Vinho Branco Seco', 2)],
  steps: [{ position: 1, text: 'Refogar o arroz' }],
  shelf_lives: [],
  missing_cost: false,
  financials: {
    ingredients_cost: '7.73',
    cost_per_portion: '7.73',
    labor_cost: '3.50',
    additional_costs: '1.80',
    other_fees: '1.20',
    consolidated_cost: '14.23',
    consolidated_cost_per_portion: '14.23',
    markup: '2.80',
    suggested_price: '39.84',
    menu_price: '42.00',
    profit: '27.77',
    margin_percent: '66.1',
    margin_band: 'target',
    cmv_percent: '18.4',
    health: 'profitable',
  },
  created_at: '2026-10-22T15:00:00Z',
  updated_at: '2026-10-22T15:00:00Z',
}

const COSTING = {
  items: [{ inventory_item_id: ARROZ_ID, cost: '1.48', missing_cost: false, sub_recipe_id: null }],
  ingredients_cost: '1.48',
  financials: RECIPE.financials,
} as RecipeCosting

let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
  window.scrollTo = () => {}
})

async function mountView(path: string, role: Role = 'admin', cached?: Recipe) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/fichas-tecnicas', name: 'fichas-tecnicas-visao-geral', component: { render: () => null } },
      { path: '/fichas-tecnicas/nova', name: 'ficha-tecnica-nova', component: RecipeFormView },
      { path: '/fichas-tecnicas/modos-conservacao', name: 'fichas-tecnicas-modos-conservacao', component: { render: () => null } },
      { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: { render: () => null } },
      { path: '/fichas-tecnicas/:recipeId/editar', name: 'ficha-tecnica-editar', component: RecipeFormView, props: true },
      { path: '/login', name: 'login', component: { render: () => null } },
      { path: '/estoque', name: 'estoque', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
    ],
  })
  // A page behind, for the back button of the browser
  await router.push('/estoque')
  await router.push(path)
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  if (cached) queryClient.setQueryData(recipeKeys.recipe(cached.id), cached)
  // Rendered by the router, as in the app: onBeforeRouteLeave works
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient }]] },
    },
  )
  await flushPromises()
}

const text = () => document.body.textContent ?? ''
const button = (label: string) => wrapper!.findAll('button').find((candidate) => candidate.text() === label)
const bodyButton = (label: string) =>
  [...document.querySelectorAll<HTMLElement>('[role="alertdialog"] button')].find((node) => node.textContent?.trim() === label)!

async function typeDecimal(name: string, value: string) {
  const input = document.querySelector<HTMLInputElement>(`input[name="${name}"]`)!
  input.dispatchEvent(new Event('focus'))
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

async function typeText(name: string, value: string) {
  const input = wrapper!.get(`input[name="${name}"]`)
  await input.setValue(value)
  await input.trigger('blur')
  await flushPromises()
}

async function addItem(term: string) {
  await button('Adicionar insumo')!.trigger('click')
  await flushPromises()
  const search = document.querySelector<HTMLInputElement>('[data-part="item-picker"] input[role="combobox"]')!
  search.value = term
  search.dispatchEvent(new Event('input'))
  await vi.waitFor(() => expect(document.querySelector('[role="option"]')).not.toBeNull(), { timeout: 2000 })
  ;(document.querySelector('[role="option"]') as HTMLElement).click()
  await flushPromises()
}

async function fillDish() {
  await typeText('name', 'Risoto de Cogumelos Trufado')
  wrapper!.findAllComponents(BaseSelect).find((select) => select.props('placeholder') === 'Escolha a categoria')!.vm.$emit('update:modelValue', PRATOS.id)
  await flushPromises()
  await addItem('arr')
  await typeDecimal('items[0].gross', '0,120')
  await typeDecimal('menuPrice', '42,00')
}

const modeSelect = (index: number) =>
  wrapper!.findAllComponents(BaseSelect).filter((select) => select.props('placeholder') === 'Escolha o modo')[index]!

async function chooseMode(index: number, modeId: string) {
  modeSelect(index).vm.$emit('update:modelValue', modeId)
  await flushPromises()
}

const shelfLine = (index: number) => wrapper!.findAll('[data-part="shelf-life-line"]')[index]!

async function submit() {
  await wrapper!.get('form').trigger('submit')
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(recipesService, 'listCategoryOptions').mockResolvedValue([PRATOS])
  vi.spyOn(recipesService, 'listServingContainers').mockResolvedValue(['Bowl Porcelana 500ml'])
  vi.spyOn(recipesService, 'searchItems').mockResolvedValue([ARROZ])
  vi.spyOn(recipesService, 'previewCosting').mockResolvedValue(COSTING)
  vi.spyOn(recipesService, 'getRecipe').mockResolvedValue(RECIPE)
  vi.spyOn(recipesService, 'listConservationModeOptions').mockResolvedValue([REFRIGERADO, QUENTE])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  history.replaceState(null, '')
  vi.restoreAllMocks()
})

describe('RecipeFormView registration', () => {
  it('sends the final dish and tells its code', async () => {
    // case 17
    const create = vi.spyOn(recipesService, 'createRecipe').mockResolvedValue(RECIPE)
    await mountView('/fichas-tecnicas/nova')
    expect(wrapper!.get('h1').text()).toBe('Cadastro de Ficha Técnica')

    await fillDish()
    await submit()

    expect(create).toHaveBeenCalledWith({
      recipe_type: 'final_dish',
      name: 'Risoto de Cogumelos Trufado',
      category_id: PRATOS.id,
      serving_container: null,
      portions: 1,
      prep_time_minutes: null,
      description: null,
      items: [{ inventory_item_id: ARROZ_ID, unit: 'kg', gross_quantity: '0.120', correction_factor: '1.00' }],
      steps: [],
      labor_cost: '0.00',
      additional_costs: '0.00',
      other_fees: '0.00',
      markup: '2.80',
      menu_price: '42.00',
    })
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain(
      'A ficha Risoto de Cogumelos Trufado foi salva com o código REC-004.',
    )
  }, 15_000)

  it('offers an item without a category', async () => {
    vi.mocked(recipesService.searchItems).mockResolvedValue([{ ...ARROZ, category: null }])
    await mountView('/fichas-tecnicas/nova')
    await button('Adicionar insumo')!.trigger('click')
    await flushPromises()
    const search = document.querySelector<HTMLInputElement>('[data-part="item-picker"] input[role="combobox"]')!
    search.value = 'arr'
    search.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(document.querySelector('[role="option"]')?.textContent).toMatch(/Arroz Arbóreo Tipo 00\s*Sem categoria/), { timeout: 2000 })
  })

  it('starts a clean form on "Cadastrar outra"', async () => {
    // case 18
    vi.spyOn(recipesService, 'createRecipe').mockResolvedValue(RECIPE)
    await mountView('/fichas-tecnicas/nova')
    await fillDish()
    await submit()

    bodyButton('Cadastrar outra').click()
    await flushPromises()

    expect((wrapper!.get('input[name="name"]').element as HTMLInputElement).value).toBe('')
    expect(wrapper!.findAll('[data-part="composition-name"]')).toHaveLength(0)
    expect(router.currentRoute.value.path).toBe('/fichas-tecnicas/nova')
  }, 15_000)

  it('puts a repeated name on the name field', async () => {
    // case 19
    const message = 'Já existe uma ficha técnica com este nome.'
    vi.spyOn(recipesService, 'createRecipe').mockRejectedValue(new ApiError(409, 'RECIPE_ALREADY_EXISTS', message, { name: message }))
    await mountView('/fichas-tecnicas/nova')
    await fillDish()
    await submit()

    expect(wrapper!.get('[data-field="name"]').text()).toContain(message)
  }, 15_000)

  it('asks before discarding the changes', async () => {
    // case 23
    await mountView('/fichas-tecnicas/nova')
    await typeText('name', 'Risoto')

    await button('Cancelar')!.trigger('click')
    await flushPromises()

    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('Descartar alterações?')
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('As informações preenchidas serão perdidas.')
  })
})

describe('RecipeFormView leaving (Tech-spec 37 §6.5)', () => {
  const dialog = () => document.querySelector('[role="alertdialog"]')
  const path = () => router.currentRoute.value.fullPath

  it.each([
    ['the menu', () => router.push('/estoque')],
    ['the back button of the browser', () => router.back()],
    ['"Voltar para Fichas Técnicas"', () => button('Voltar para Fichas Técnicas')!.trigger('click')],
  ])('asks before leaving by %s, and stays on "Continuar editando" (case 10)', async (_way, leave) => {
    await mountView('/fichas-tecnicas/nova')
    await typeText('name', 'Risoto')

    void leave()
    await flushPromises()
    await vi.waitFor(() => expect(dialog()?.textContent).toContain('Descartar alterações?'))
    expect(path()).toBe('/fichas-tecnicas/nova')

    bodyButton('Continuar editando').click()
    await flushPromises()
    expect(path()).toBe('/fichas-tecnicas/nova')
    expect((wrapper!.get('input[name="name"]').element as HTMLInputElement).value).toBe('Risoto')
  })

  it('goes to the asked page on "Descartar" (case 10)', async () => {
    await mountView('/fichas-tecnicas/nova')
    await typeText('name', 'Risoto')
    await router.push('/estoque?pagina=2')
    await flushPromises()

    bodyButton('Descartar').click()
    await flushPromises()

    expect(path()).toBe('/estoque?pagina=2')
  })

  it('leaves at once without changes, to the login, and warns the browser only with changes (case 11)', async () => {
    const closing = () => {
      const event = new Event('beforeunload', { cancelable: true })
      window.dispatchEvent(event)
      return event.defaultPrevented
    }
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    expect(closing()).toBe(false)

    await typeDecimal('menuPrice', '45,00')
    expect(closing()).toBe(true)
    await router.push('/login')
    expect(path()).toBe('/login')
    expect(closing()).toBe(false)
    wrapper!.unmount()

    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    await router.push('/estoque')
    expect(path()).toBe('/estoque')
  })

  it('leaves at once after saving (case 11)', async () => {
    vi.spyOn(recipesService, 'updateRecipe').mockResolvedValue({
      ...RECIPE,
      financials: { ...RECIPE.financials!, menu_price: '45.00' } as Recipe['financials'],
    })
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    await typeDecimal('menuPrice', '45,00')
    await submit()

    // Back on the page of the recipe, with the notice (Tech-spec 38 · case 6)
    expect(path()).toBe(`/fichas-tecnicas/${RECIPE_ID}`)
    expect(takeNotice()).toEqual({ message: 'Alterações salvas.', tone: 'success' })
  })

  it.each(['Cancelar', 'Voltar para a ficha'])('goes from the edition to the recipe by "%s"', async (label) => {
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    await button(label)!.trigger('click')
    await flushPromises()

    expect(path()).toBe(`/fichas-tecnicas/${RECIPE_ID}`)
  })

  it('leaves at once after the registration (case 11)', async () => {
    vi.spyOn(recipesService, 'createRecipe').mockResolvedValue(RECIPE)
    await mountView('/fichas-tecnicas/nova')
    await fillDish()
    await submit()

    bodyButton('Ver ficha').click()
    await flushPromises()

    expect(path()).toBe(`/fichas-tecnicas/${RECIPE_ID}`)
  }, 15_000)
})

describe('RecipeFormView copy (Tech-spec 37 §6.6)', () => {
  const SUB_COPY: Recipe = {
    ...RECIPE,
    recipe_type: 'sub_recipe',
    name: 'Molho Pomodoro',
    category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d70', name: 'Antigas', is_active: false },
    yield_quantity: '2.500',
    portions: 10,
    inventory_item: { id: '44444444-4444-4444-8444-444444444444', unit: 'kg', is_active: true },
    shelf_lives: [
      {
        conservation_mode_id: REFRIGERADO.id,
        name: 'Refrigerado',
        temperature_range: 'até 4 °C',
        is_active: true,
        shelf_life: { value: 3, unit: 'days', hours: 72 },
        max_shelf_life: { value: 5, unit: 'days', hours: 120 },
      },
    ],
    financials: {
      ingredients_cost: '25.90',
      cost_per_portion: '2.59',
      ingredients_cost_per_unit: '10.3600',
      labor_cost: '5.00',
      losses_cost: '0.00',
      consolidated_cost: '30.90',
      cost_per_unit: '12.3600',
      cost_per_dose: '3.09',
    },
  }
  const copyPath = `/fichas-tecnicas/nova?copiar=${RECIPE_ID}`
  const valueOf = (name: string) => (wrapper!.get(`input[name="${name}"]`).element as HTMLInputElement).value

  it('fills the form from a dish and sends nothing until it is saved (case 12)', async () => {
    const create = vi.spyOn(recipesService, 'createRecipe').mockResolvedValue(RECIPE)
    await mountView(copyPath)

    expect(text()).toContain('Cópia de Risoto de Cogumelos Trufado. Nada foi salvo ainda.')
    expect(valueOf('name')).toBe('Cópia de Risoto de Cogumelos Trufado')
    expect(valueOf('menuPrice')).toBe('42,00')
    // The old fees of 1,20 go into the additional costs of 1,80
    expect(valueOf('additionalCosts')).toBe('3,00')
    expect(wrapper!.find('[data-field="otherFees"]').exists()).toBe(false)
    expect(wrapper!.findAll('[data-part="composition-name"]')).toHaveLength(2)
    const name = document.activeElement as HTMLInputElement
    expect(name.name).toBe('name')
    expect([name.selectionStart, name.selectionEnd]).toEqual([0, name.value.length])
    expect(create).not.toHaveBeenCalled()

    // Already a change: leaving asks
    await router.push('/estoque')
    await flushPromises()
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('Descartar alterações?')
    bodyButton('Continuar editando').click()
    await flushPromises()

    await submit()
    expect(create).toHaveBeenCalledWith(
      expect.objectContaining({ name: 'Cópia de Risoto de Cogumelos Trufado', category_id: PRATOS.id, other_fees: '0.00', additional_costs: '3.00' }),
    )
  }, 15_000)

  it('starts a clean registration after the copy is saved', async () => {
    vi.spyOn(recipesService, 'createRecipe').mockResolvedValue(RECIPE)
    await mountView(copyPath)
    await submit()

    bodyButton('Cadastrar outra').click()
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe('/fichas-tecnicas/nova')
    expect(valueOf('name')).toBe('')
    expect(text()).not.toContain('Nada foi salvo ainda.')
  }, 15_000)

  it('fills a preparation without stock nor inactive category, with its shelf life (case 13)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(SUB_COPY)
    await mountView(copyPath)

    expect(valueOf('name')).toBe('Cópia de Molho Pomodoro')
    expect([valueOf('initialStock'), valueOf('minStock'), valueOf('maxStock')]).toEqual(['', '', ''])
    expect(shelfLine(0).text()).toContain('Refrigerado')
    const category = wrapper!.findAllComponents(BaseSelect).find((select) => select.props('placeholder') === 'Escolha a categoria')!
    expect(category.props('modelValue')).toBeNull()
  })

  it('does not copy a dish with portions to solve (case 14)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...RECIPE, portions: 4 })
    await mountView(copyPath)

    expect(text()).toContain('Resolva as porções desta ficha antes de duplicar.')
    expect(wrapper!.find('form').exists()).toBe(false)
    await button('Abrir a ficha')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe(`/fichas-tecnicas/${RECIPE_ID}`)
  })

  it('shows the recipe as not found for a bad id or another company (case 14)', async () => {
    await mountView('/fichas-tecnicas/nova?copiar=abc')
    expect(wrapper!.get('h1').text()).toBe('Ficha técnica não encontrada.')
    wrapper!.unmount()

    vi.mocked(recipesService.getRecipe).mockRejectedValue(new ApiError(404, 'RECIPE_NOT_FOUND', 'Ficha técnica não encontrada.'))
    await mountView(copyPath)
    expect(wrapper!.get('h1').text()).toBe('Ficha técnica não encontrada.')
  })
})

describe('RecipeFormView costs (Tech-spec 37)', () => {
  it('keeps the fees of an old recipe until they are saved as zero (case 1)', async () => {
    const zeroed = { ...RECIPE, financials: { ...RECIPE.financials!, other_fees: '0.00' } as Recipe['financials'] }
    const update = vi.spyOn(recipesService, 'updateRecipe').mockResolvedValue(zeroed)
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    await typeDecimal('otherFees', '0,00')
    expect(wrapper!.find('[data-field="otherFees"]').exists()).toBe(true)
    await submit()

    expect(update).toHaveBeenCalledWith(RECIPE_ID, { other_fees: '0.00' })

    // The next edition has nothing to zero
    vi.mocked(recipesService.getRecipe).mockResolvedValue(zeroed)
    await router.push(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    await flushPromises()
    expect(wrapper!.find('input[name="menuPrice"]').exists()).toBe(true)
    expect(wrapper!.find('[data-field="otherFees"]').exists()).toBe(false)
  })

  it('has no old fees in a new recipe nor in one at zero (case 1)', async () => {
    await mountView('/fichas-tecnicas/nova')
    expect(wrapper!.find('[data-field="otherFees"]').exists()).toBe(false)
  })

  it('names the ingredient without cost, and the recipe can still be saved (case 2)', async () => {
    const incomplete: Recipe = {
      ...RECIPE,
      missing_cost: true,
      items: [RECIPE.items[0]!, { ...RECIPE.items[1]!, cost: '0.00', missing_cost: true }],
      financials: {
        ...RECIPE.financials!,
        suggested_price: null,
        profit: null,
        margin_percent: null,
        margin_band: null,
        cmv_percent: null,
        health: null,
      } as Recipe['financials'],
    }
    vi.mocked(recipesService.getRecipe).mockResolvedValue(incomplete)
    const update = vi.spyOn(recipesService, 'updateRecipe').mockResolvedValue(incomplete)
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    expect(wrapper!.get('[data-part="missing-costs"]').text()).toContain('Falta o custo de Vinho Branco Seco.')
    await typeText('name', 'Risoto da casa')
    await submit()
    expect(update).toHaveBeenCalledWith(RECIPE_ID, { name: 'Risoto da casa' })
  })

  it('shows the same cost of the ingredients in the composition and in the card (case 6)', async () => {
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    expect(wrapper!.get('[data-part="composition-total"]').text()).toContain('R$ 7,73')
    expect(wrapper!.get('[data-part="ingredients-cost"]').text()).toBe('R$ 7,73')
  })
})

describe('RecipeFormView edition', () => {
  it('opens the recipe with its code and type, without the type cards', async () => {
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    expect(wrapper!.get('h1').text()).toBe('Risoto de Cogumelos Trufado')
    expect(wrapper!.get('[data-part="subtitle"]').text()).toBe('REC-004 · Prato')
    expect(wrapper!.find('[data-field="recipeType"]').exists()).toBe(false)
    expect(wrapper!.findAll('[data-part="composition-name"]')).toHaveLength(2)
  })

  it('opens a recipe already read without an error (found in Storybook)', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    await expect(mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`, 'admin', RECIPE)).resolves.toBeUndefined()

    expect((wrapper!.get('input[name="name"]').element as HTMLInputElement).value).toBe('Risoto de Cogumelos Trufado')
    expect(warn).not.toHaveBeenCalled()
  })

  it('opens untouched: a saved factor of 4 places is not an edit', async () => {
    const update = vi.spyOn(recipesService, 'updateRecipe').mockResolvedValue(RECIPE)
    const mushrooms = { ...line(VINHO_ID, 'Mix de Cogumelos', 2), gross_quantity: '0.080', net_quantity: '0.070', correction_factor: '1.1429' }
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...RECIPE, items: [RECIPE.items[0]!, mushrooms] })
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    expect((wrapper!.get('input[name="items[1].factor"]').element as HTMLInputElement).value).toBe('1,14')
    const closing = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(closing)
    expect(closing.defaultPrevented).toBe(false)

    await typeDecimal('menuPrice', '45,00')
    await submit()
    expect(update).toHaveBeenCalledWith(RECIPE_ID, { menu_price: '45.00' })
  })

  it('shows an API error of the second line below it', async () => {
    // case 20
    const message = 'Referência circular: Risoto → Base → Risoto.'
    vi.spyOn(recipesService, 'updateRecipe').mockRejectedValue(
      new ApiError(422, 'CIRCULAR_REFERENCE', message, { 'items.1.inventory_item_id': message }),
    )
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    await typeDecimal('menuPrice', '45,00')
    await submit()

    const rows = wrapper!.findAll('tbody tr')
    const errorRow = rows.findIndex((row) => row.attributes('data-part') === 'expanded')
    expect(rows[errorRow]!.text()).toBe(message)
    expect(rows[errorRow - 1]!.attributes('data-key')).toBe(VINHO_ID)
  })

  it('keeps the message under its line after another one is removed (Tech-spec 37 · case 8)', async () => {
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    // Only the wine is left without quantity
    await typeDecimal('items[1].gross', '')
    await wrapper!.get('input[name="items[1].gross"]').trigger('blur')
    await flushPromises()
    await wrapper!.get('button[aria-label="Remover Arroz Arbóreo Tipo 00"]').trigger('click')
    await flushPromises()

    const rows = wrapper!.findAll('tbody tr')
    expect(rows).toHaveLength(2)
    expect(rows[0]!.attributes('data-key')).toBe(VINHO_ID)
    expect(rows[1]!.text()).toBe('Informe a quantidade bruta.')
  })

  it('offers to reactivate an inactive recipe', async () => {
    // case 21
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...RECIPE, is_active: false })
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    expect(text()).toContain('Esta ficha está inativa. Ela não entra nos indicadores de Fichas Técnicas.')
    expect(button('Reativar')).toBeDefined()
  })

  it('shows "Ficha técnica não encontrada." for a recipe of another company', async () => {
    // case 24
    vi.mocked(recipesService.getRecipe).mockRejectedValue(new ApiError(404, 'RECIPE_NOT_FOUND', 'Ficha técnica não encontrada.'))
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    expect(wrapper!.get('h1').text()).toBe('Ficha técnica não encontrada.')
    expect(button('Voltar para Fichas Técnicas')).toBeDefined()
  })
})

describe('RecipeFormView of a dish with several portions (Tech-spec 30)', () => {
  const OLD: Recipe = { ...RECIPE, portions: 4, yield_quantity: '1.000', yield_unit: 'un' }
  const VALUES = { labor_cost: '3.50', additional_costs: '1.80', other_fees: '0.00', cost_per_dish: '3.56' }
  const SINGLE_DISH: SingleDishPreview = { portions: 4, items: [], before: VALUES, after: VALUES }
  const notice = () => wrapper!.find('[data-part="single-dish-notice"]')
  const dialogButton = (label: string) =>
    [...document.querySelectorAll<HTMLElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === label)!

  beforeEach(() => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(OLD)
    vi.spyOn(recipesService, 'previewSingleDish').mockResolvedValue(SINGLE_DISH)
  })

  it('asks whether the quantities are of all the portions or of one dish', async () => {
    // case 1
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`, 'stockist')
    expect(notice().text()).toContain('Esta ficha está com 4 porções')
    expect(notice().text()).toContain(
      'Cada venda conta a receita inteira, e o consumo esperado sai 4 vezes maior. As quantidades abaixo são de 4 pratos ou de 1?',
    )
    expect(button('São de 4: dividir por 4')!.attributes('disabled')).toBeUndefined()
    expect(button('Já são de 1 prato')!.attributes('disabled')).toBeUndefined()
  })

  it('has no notice in a dish of one portion, a preparation or a new recipe', async () => {
    // case 1
    vi.mocked(recipesService.getRecipe).mockResolvedValue(RECIPE)
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    expect(notice().exists()).toBe(false)
    wrapper!.unmount()

    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...OLD, recipe_type: 'sub_recipe' })
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    expect(notice().exists()).toBe(false)
    wrapper!.unmount()

    await mountView('/fichas-tecnicas/nova')
    expect(notice().exists()).toBe(false)
  })

  it('does not promise a wrong consumption when the old yield is another', async () => {
    // case 2
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...OLD, yield_quantity: '4.000' })
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    expect(notice().text()).toContain('Agora toda ficha de prato é de 1 prato. As quantidades abaixo são de 4 pratos ou de 1?')
    expect(notice().text()).not.toContain('Cada venda conta')
  })

  it('waits for the changes to be saved or discarded', async () => {
    // case 4
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    expect(notice().text()).not.toContain('Salve ou descarte')
    await typeDecimal('menuPrice', '45,00')

    expect(notice().text()).toContain('Salve ou descarte as alterações antes de responder.')
    expect(button('São de 4: dividir por 4')!.attributes('disabled')).toBeDefined()
    expect(button('Já são de 1 prato')!.attributes('disabled')).toBeDefined()
  })

  it.each([
    ['São de 4: dividir por 4', 'Dividir por 4', 'Ficha dividida por 4.'],
    ['Já são de 1 prato', 'Confirmar', 'Ficha corrigida para 1 prato.'],
  ])('starts over from the converted recipe: %s', async (answer, confirm, message) => {
    // case 5
    const update = vi.spyOn(recipesService, 'updateRecipe')
    const converted = { ...OLD, portions: 1, items: [{ ...OLD.items[0]!, gross_quantity: '0.030', net_quantity: '0.030' }, OLD.items[1]!] }
    vi.spyOn(recipesService, 'applySingleDish').mockResolvedValue(converted)
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    await button(answer)!.trigger('click')
    await flushPromises()
    dialogButton(confirm).click()
    await flushPromises()

    expect(text()).toContain(message)
    expect(notice().exists()).toBe(false)
    // The notice left with the button that opened the dialog (verification of the import, finding 2)
    expect(document.activeElement?.id).toBe('recipe-form-title')
    expect((wrapper!.get('input[name="items[0].gross"]').element as HTMLInputElement).value).toBe('0,030')
    // Nothing is pending: leaving does not ask
    await button('Cancelar')!.trigger('click')
    expect(document.querySelector('[role="alertdialog"]')).toBeNull()
    expect(update).not.toHaveBeenCalled()
  })

  it('reloads a recipe changed by someone else and says so', async () => {
    const message = 'Esta ficha mudou. Abra de novo para ver como está.'
    vi.spyOn(recipesService, 'applySingleDish').mockRejectedValue(new ApiError(409, 'RECIPE_PORTIONS_CHANGED', message))
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    await button('São de 4: dividir por 4')!.trigger('click')
    await flushPromises()
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...OLD, portions: 1, name: 'Risoto de Funghi' })
    dialogButton('Dividir por 4').click()
    await flushPromises()

    expect(text()).toContain(message)
    expect(notice().exists()).toBe(false)
    // The notice left with the button that opened the dialog (verification of the import, finding 2)
    expect(document.activeElement?.id).toBe('recipe-form-title')
    expect((wrapper!.get('input[name="name"]').element as HTMLInputElement).value).toBe('Risoto de Funghi')
  })

  it('shows the missing page when the recipe is gone', async () => {
    vi.mocked(recipesService.previewSingleDish).mockRejectedValue(new ApiError(404, 'RECIPE_NOT_FOUND', 'Ficha técnica não encontrada.'))
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    await button('São de 4: dividir por 4')!.trigger('click')
    await flushPromises()
    expect(wrapper!.get('h1').text()).toBe('Ficha técnica não encontrada.')
  })
})

describe('RecipeFormView of a sub-recipe (Tech-spec 08)', () => {
  const SUB: Recipe = {
    ...RECIPE,
    id: RECIPE_ID,
    code: 'REC-007',
    recipe_type: 'sub_recipe',
    name: 'Molho Pomodoro Rústico Base',
    serving_container: null,
    yield_quantity: '2.500',
    portions: 10,
    inventory_item: { id: '44444444-4444-4444-8444-444444444444', unit: 'kg', is_active: true },
    shelf_lives: [
      {
        conservation_mode_id: REFRIGERADO.id,
        name: 'Refrigerado',
        temperature_range: 'até 4 °C',
        is_active: true,
        shelf_life: { value: 3, unit: 'days', hours: 72 },
        max_shelf_life: { value: 5, unit: 'days', hours: 120 },
      },
    ],
    financials: {
      ingredients_cost: '25.90',
      cost_per_portion: '2.59',
      ingredients_cost_per_unit: '10.3600',
      labor_cost: '5.00',
      losses_cost: '0.00',
      consolidated_cost: '30.90',
      cost_per_unit: '12.3600',
      cost_per_dose: '3.09',
    },
  }

  async function fillSubRecipe() {
    await typeText('name', 'Molho Pomodoro Rústico Base')
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('placeholder') === 'Escolha a categoria')!.vm.$emit('update:modelValue', PRATOS.id)
    await flushPromises()
    await typeDecimal('yieldQuantity', '2,500')
    await typeDecimal('minStock', '1')
    await typeDecimal('maxStock', '5')
    await addItem('arr')
    await typeDecimal('items[0].gross', '0,120')
    await chooseMode(0, REFRIGERADO.id)
  }

  it('creates the sub-recipe with its stock and tells that the item is in the inventory', async () => {
    // case 07
    const create = vi.spyOn(recipesService, 'createRecipe').mockResolvedValue(SUB)
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')

    await fillSubRecipe()
    await submit()

    expect(create).toHaveBeenCalledWith(
      expect.objectContaining({
        recipe_type: 'sub_recipe',
        name: 'Molho Pomodoro Rústico Base',
        control_unit: 'kg',
        yield_quantity: '2.500',
        losses_cost: '0.00',
        min_stock: '1.000',
        max_stock: '5.000',
        initial_stock: '0',
        shelf_lives: [{ conservation_mode_id: REFRIGERADO.id, value: 3, unit: 'days' }],
      }),
    )
    expect(create.mock.calls[0]![0]).not.toHaveProperty('menu_price')
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain(
      'A ficha Molho Pomodoro Rústico Base foi salva com o código REC-007, e o insumo produzido já está no estoque.',
    )
  }, 15_000)

  it('puts an item with the same name on the name field', async () => {
    // case 08
    const message = 'Já existe um insumo com este nome.'
    vi.spyOn(recipesService, 'createRecipe').mockRejectedValue(new ApiError(409, 'ITEM_ALREADY_EXISTS', message, { name: message }))
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')
    await fillSubRecipe()
    await submit()

    expect(wrapper!.get('[data-field="name"]').text()).toContain(message)
  }, 15_000)

  it('puts a refused initial stock on its field', async () => {
    // case 09
    const message = 'Os ingredientes ainda não têm custo. Salve sem estoque inicial e lance um ajuste no estoque depois.'
    vi.spyOn(recipesService, 'createRecipe').mockRejectedValue(
      new ApiError(422, 'THEORETICAL_COST_REQUIRED', message, { initial_stock: message }),
    )
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')
    await fillSubRecipe()
    await typeDecimal('initialStock', '5')
    await submit()

    expect(wrapper!.get('[data-field="initialStock"]').text()).toContain(message)
  }, 15_000)

  it('keeps the link for the admin, without a stock level in the composition (Tech-spec 37 · case 7)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(SUB)
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    expect(wrapper!.get('[data-part="semi-prepared-link"]').text()).toContain('Ver insumo no estoque')
    expect(text()).not.toContain('Estoque normal')
  })

  it('links the edition to its item, without the stock card', async () => {
    // case 10
    vi.mocked(recipesService.getRecipe).mockResolvedValue(SUB)
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    const notice = wrapper!.get('[data-part="semi-prepared-link"]')
    expect(notice.text()).toContain('Ver insumo no estoque')
    expect(notice.get('a').attributes('href')).toBe('/estoque/insumos/44444444-4444-4444-8444-444444444444')
    expect(notice.get('[data-part="control-unit"]').text()).toBe('Unidade de controle: Quilograma (kg)')
    expect(wrapper!.find('input[name="minStock"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="rename-hint"]').text()).toBe('Renomear o preparo também renomeia o insumo no Estoque.')
    expect(button('Salvar preparo')).toBeDefined()
  })

  it('switches the fields and keeps name, composition and steps', async () => {
    // case 11
    await mountView('/fichas-tecnicas/nova')
    await typeText('name', 'Molho da casa')
    await addItem('arr')
    expect(text()).toContain('Dados Financeiros da Ficha')

    ;[...document.querySelectorAll<HTMLElement>('[role="radio"]')].find((card) => card.textContent?.includes('Preparo'))!.click()
    await flushPromises()

    expect(text()).toContain('Dados Financeiros do Preparo')
    expect(text()).toContain('Estoque do insumo produzido')
    expect(wrapper!.find('input[name="menuPrice"]').exists()).toBe(false)
    expect((wrapper!.get('input[name="name"]').element as HTMLInputElement).value).toBe('Molho da casa')
    expect(wrapper!.findAll('[data-part="composition-name"]')).toHaveLength(1)
  }, 15_000)
})

describe('RecipeFormView category groups (Tech-spec 21 §8)', () => {
  const CALDOS = { id: '2b1f0a9c-8d7e-4c2a-9d3e-7c0e8a3e1f5b', name: 'Caldos' }
  const categorySelect = () =>
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('placeholder') === 'Escolha a categoria')!
  const chooseType = async (label: string) => {
    ;[...document.querySelectorAll<HTMLElement>('[role="radio"]')].find((card) => card.textContent?.includes(label))!.click()
    await flushPromises()
  }

  it('reads the categories of the group of the type, and the other group when the type changes', async () => {
    // case 20
    const options = vi.mocked(recipesService.listCategoryOptions)
    await mountView('/fichas-tecnicas/nova')
    expect(options).toHaveBeenLastCalledWith('dish')

    await chooseType('Preparo')

    expect(options).toHaveBeenLastCalledWith('production')
  })

  it('opens already in the type of the tab and reads the group of that type', async () => {
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')

    expect(recipesService.listCategoryOptions).toHaveBeenLastCalledWith('production')
  })

  it('clears a category that does not belong to the group of the new type and says why', async () => {
    // case 21
    vi.mocked(recipesService.listCategoryOptions).mockImplementation(async (group) => (group === 'production' ? [CALDOS] : [PRATOS]))
    await mountView('/fichas-tecnicas/nova')
    categorySelect().vm.$emit('update:modelValue', PRATOS.id)
    await flushPromises()

    await chooseType('Preparo')

    expect(categorySelect().props('modelValue')).toBeNull()
    expect(text()).toContain('A categoria foi removida: não pertence ao grupo de Preparos.')

    categorySelect().vm.$emit('update:modelValue', CALDOS.id)
    await flushPromises()
    expect(text()).not.toContain('A categoria foi removida')
  })

  it('keeps a category that is in both groups when the type changes', async () => {
    vi.mocked(recipesService.listCategoryOptions).mockResolvedValue([PRATOS])
    await mountView('/fichas-tecnicas/nova')
    categorySelect().vm.$emit('update:modelValue', PRATOS.id)
    await flushPromises()

    await chooseType('Preparo')

    expect(categorySelect().props('modelValue')).toBe(PRATOS.id)
    expect(text()).not.toContain('A categoria foi removida')
  })

  it('keeps the category of a saved recipe that left the group, marked as out of it', async () => {
    // case 22
    vi.mocked(recipesService.listCategoryOptions).mockResolvedValue([CALDOS])
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    expect(categorySelect().props('modelValue')).toBe(PRATOS.id)
    expect(categorySelect().props('options')).toContainEqual({ value: PRATOS.id, label: 'Pratos Principais (fora do grupo)' })
    expect(text()).not.toContain('A categoria foi removida')
  })

  it('shows the API message on the category when it is not in the group, and reloads the options', async () => {
    // case 23
    const message = 'Esta categoria não pertence ao grupo de Pratos.'
    vi.spyOn(recipesService, 'createRecipe').mockRejectedValue(
      new ApiError(422, 'CATEGORY_NOT_IN_RECIPE_GROUP', message, { category_id: message }),
    )
    await mountView('/fichas-tecnicas/nova')
    await fillDish()
    const before = vi.mocked(recipesService.listCategoryOptions).mock.calls.length

    await submit()

    expect(wrapper!.get('[data-field="categoryId"]').text()).toContain(message)
    expect(vi.mocked(recipesService.listCategoryOptions).mock.calls.length).toBeGreaterThan(before)
  }, 15_000)
})

describe('RecipeFormView "Validade" block (Tech-spec 11)', () => {
  async function newSubRecipe() {
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')
    await typeText('name', 'Molho de Tomate Base')
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('placeholder') === 'Escolha a categoria')!.vm.$emit('update:modelValue', PRATOS.id)
    await flushPromises()
    await typeDecimal('yieldQuantity', '10')
    await typeDecimal('minStock', '1')
    await typeDecimal('maxStock', '5')
    await addItem('arr')
    await typeDecimal('items[0].gross', '0,120')
  }

  it('fills the default period of the chosen mode', async () => {
    // case 9
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')

    expect(wrapper!.get('[data-field="shelfLives"]').text()).toContain('Validade')
    expect(wrapper!.findAll('[data-part="shelf-life-line"]')).toHaveLength(1)
    await chooseMode(0, REFRIGERADO.id)

    expect((shelfLine(0).get('input[name="shelfLives[0].value"]').element as HTMLInputElement).value).toBe('3')
    expect(shelfLine(0).text()).toContain('dias')
    expect(shelfLine(0).get('[data-part="ceiling"]').text()).toBe('5 dias')
  })

  it('shows the error of a period above the ceiling at once', async () => {
    // case 10
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')
    await chooseMode(0, QUENTE.id)
    await typeText('shelfLives[0].value', '8')

    expect(shelfLine(0).text()).toContain('Acima do teto do modo (6 horas).')
  })

  it('marks the first line as the default and moves it with the buttons', async () => {
    // case 11
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')
    await chooseMode(0, REFRIGERADO.id)
    await button('Adicionar modo')!.trigger('click')
    await flushPromises()
    await chooseMode(1, QUENTE.id)

    expect(shelfLine(0).text()).toContain('Padrão na conclusão')
    expect(shelfLine(1).text()).not.toContain('Padrão na conclusão')

    await wrapper!.get('button[aria-label="Mover modo 2 para cima"]').trigger('click')
    await flushPromises()

    expect(shelfLine(0).get('[data-part="ceiling"]').text()).toBe('6 horas')
    expect(shelfLine(0).text()).toContain('Padrão na conclusão')
  })

  it('does not save a sub-recipe without a mode', async () => {
    // case 12
    const create = vi.spyOn(recipesService, 'createRecipe').mockResolvedValue(RECIPE)
    await newSubRecipe()
    await submit()

    expect(create).not.toHaveBeenCalled()
    expect(shelfLine(0).text()).toContain('Escolha o modo de conservação.')

    await shelfLine(0).get('button[aria-label="Remover modo 1"]').trigger('click')
    await flushPromises()
    expect(wrapper!.get('[data-field="shelfLives"]').text()).toContain('Cadastre pelo menos um modo de conservação.')
  }, 15_000)

  it('shows SHELF_LIFE_REQUIRED and a refused line of the API on the block', async () => {
    // case 12
    const message = 'Acima do teto do modo (5 dias).'
    vi.spyOn(recipesService, 'createRecipe').mockRejectedValue(
      new ApiError(422, 'SHELF_LIFE_ABOVE_MAX', message, { 'shelf_lives.0.value': message }),
    )
    await newSubRecipe()
    await chooseMode(0, REFRIGERADO.id)
    await submit()

    expect(shelfLine(0).text()).toContain(message)
  }, 15_000)

  it('asks for the block when editing an old sub-recipe without shelf life', async () => {
    // case 13
    const update = vi.spyOn(recipesService, 'updateRecipe').mockResolvedValue(RECIPE)
    const old: Recipe = {
      ...RECIPE,
      recipe_type: 'sub_recipe',
      name: 'Creme de Confeiteiro',
      serving_container: null,
      inventory_item: { id: '44444444-4444-4444-8444-444444444444', unit: 'kg', is_active: true },
      shelf_lives: [],
      financials: null,
    }
    vi.mocked(recipesService.getRecipe).mockResolvedValue(old)
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)

    await typeText('name', 'Creme de Confeiteiro Clássico')
    await submit()
    expect(update).not.toHaveBeenCalled()
    expect(shelfLine(0).text()).toContain('Escolha o modo de conservação.')

    await chooseMode(0, REFRIGERADO.id)
    await submit()
    expect(update).toHaveBeenCalledWith(RECIPE_ID, {
      name: 'Creme de Confeiteiro Clássico',
      shelf_lives: [{ conservation_mode_id: REFRIGERADO.id, value: 3, unit: 'days' }],
    })
  })

  it('does not show the block on a final dish', async () => {
    // case 14
    await mountView(`/fichas-tecnicas/${RECIPE_ID}/editar`)
    expect(wrapper!.find('[data-field="shelfLives"]').exists()).toBe(false)
    wrapper!.unmount()
    await mountView('/fichas-tecnicas/nova')
    expect(wrapper!.find('[data-field="shelfLives"]').exists()).toBe(false)
  })

  it('links to the modes page for an admin only', async () => {
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita')
    expect(wrapper!.get('[data-field="shelfLives"]').find('a').text()).toContain('Gerenciar modos')
    wrapper!.unmount()
    await mountView('/fichas-tecnicas/nova?tipo=sub-receita', 'stockist')
    expect(wrapper!.get('[data-field="shelfLives"]').find('a').exists()).toBe(false)
  })
})
