import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { handNotice, takeNotice } from '../composables/useRecipeNavigation'
import { recipesService } from '../service'
import type { FinalDishFinancials, Paginated, Recipe, RecipeHistoryEntry, SingleDishPreview } from '../types'
import RecipeDetailView from './RecipeDetailView.vue'

const RECIPE_ID = '11111111-1111-4111-8111-111111111111'
const MOLHO_ID = '99999999-1111-4111-8111-111111111111'
const ITEM_ID = '44444444-4444-4444-8444-444444444444'

const line = (position: number, name: string, extra: Partial<Recipe['items'][number]> = {}): Recipe['items'][number] => ({
  id: `2222222${position}-2222-4222-8222-222222222222`,
  position,
  inventory_item: { id: `3333333${position}-3333-4333-8333-333333333333`, name, kind: 'raw', unit: 'kg', is_active: true, sub_recipe_id: null },
  unit: 'g',
  gross_quantity: '120.000',
  net_quantity: '105.000',
  correction_factor: '1.1429',
  cost: '1.48',
  missing_cost: false,
  ...extra,
})

const FINANCIALS: FinalDishFinancials = {
  ingredients_cost: '7.73',
  cost_per_portion: '7.73',
  labor_cost: '3.50',
  additional_costs: '1.80',
  other_fees: '0.00',
  consolidated_cost: '13.03',
  consolidated_cost_per_portion: '13.03',
  markup: '2.80',
  suggested_price: '36.48',
  menu_price: '42.00',
  profit: '28.97',
  margin_percent: '69.0',
  margin_band: 'target',
  cmv_percent: '18.4',
  health: 'profitable',
}

const DISH: Recipe = {
  id: RECIPE_ID,
  code: 'REC-018',
  recipe_type: 'final_dish',
  name: 'Risoto de Cogumelos',
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Massas', is_active: true },
  is_active: true,
  serving_container: 'Bowl Porcelana 500ml',
  description: 'Cremoso e trufado.',
  yield_quantity: '1.000',
  yield_unit: 'un',
  portions: 1,
  prep_time_minutes: 70,
  inventory_item: null,
  items: [
    line(1, 'Arroz Arbóreo'),
    line(2, 'Molho Rústico', {
      inventory_item: { id: ITEM_ID, name: 'Molho Rústico', kind: 'semi_prepared', unit: 'kg', is_active: true, sub_recipe_id: MOLHO_ID },
    }),
  ],
  steps: [
    // The API counts from 0
    { position: 0, text: 'Refogar o arroz.' },
    { position: 1, text: 'Juntar o molho.' },
  ],
  shelf_lives: [],
  missing_cost: false,
  financials: FINANCIALS,
  created_at: '2026-10-22T15:00:00Z',
  updated_at: '2026-10-22T15:00:00Z',
}

const mode = (id: string, name: string, value: number, unit: 'days' | 'hours', isActive = true) => ({
  conservation_mode_id: id,
  name,
  temperature_range: 'até 4 °C',
  is_active: isActive,
  shelf_life: { value, unit, hours: unit === 'days' ? value * 24 : value },
  max_shelf_life: null,
})

const PREPARATION: Recipe = {
  ...DISH,
  id: MOLHO_ID,
  code: 'REC-007',
  recipe_type: 'sub_recipe',
  name: 'Molho Rústico',
  serving_container: null,
  description: null,
  yield_quantity: '2.500',
  yield_unit: 'kg',
  portions: 10,
  prep_time_minutes: null,
  inventory_item: { id: ITEM_ID, unit: 'kg', is_active: true },
  items: [line(1, 'Tomate')],
  steps: [],
  shelf_lives: [
    mode('0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41', 'Refrigerado', 3, 'days'),
    mode('0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d42', 'Quente', 4, 'hours', false),
  ],
  financials: {
    ingredients_cost: '30.49',
    cost_per_portion: '3.05',
    ingredients_cost_per_unit: '12.1960',
    labor_cost: '5.00',
    losses_cost: '0.00',
    consolidated_cost: '35.49',
    cost_per_unit: '14.1960',
    cost_per_dose: '3.55',
  },
}

/** What the cook and the device receive: no value in R$. */
const forCook = (recipe: Recipe): Recipe => ({ ...recipe, financials: null, items: recipe.items.map((item) => ({ ...item, cost: null })) })

const historyPage = (entries: Partial<RecipeHistoryEntry>[], total = entries.length): Paginated<RecipeHistoryEntry> => ({
  data: entries.map((entry, index) => ({
    id: `5555555${index}-5555-4555-8555-555555555555`,
    actor_name: 'Rafael Souza',
    action: 'update',
    changes: null,
    created_at: '2026-12-30T12:00:00Z',
    ...entry,
  })),
  meta: { page: 1, page_size: 10, total_items: total, total_pages: Math.ceil(total / 10) },
})

let wrapper: VueWrapper | undefined
let router: Router
let queryClient: QueryClient

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

async function mountDetail(role: Role = 'admin', id = RECIPE_ID) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
  const page = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/fichas-tecnicas', name: 'fichas-tecnicas-visao-geral', component: page },
      { path: '/fichas-tecnicas/nova', name: 'ficha-tecnica-nova', component: page },
      { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: RecipeDetailView, props: true },
      { path: '/fichas-tecnicas/:recipeId/editar', name: 'ficha-tecnica-editar', component: page },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: page },
    ],
  })
  await router.push(`/fichas-tecnicas/${id}`)
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
}

const text = () => document.body.textContent!.replaceAll('\u00a0', ' ')
const part = (name: string) => wrapper!.find(`[data-part="${name}"]`)
const parts = (name: string) => wrapper!.findAll(`[data-part="${name}"]`)
const plain = (value: string) => value.replaceAll('\u00a0', ' ').replace(/\s+/g, ' ').trim()
/** The words of an element, a space between its parts (badges and columns are apart on the screen). */
function words(element: Element): string {
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT)
  const found: string[] = []
  while (walker.nextNode()) found.push(walker.currentNode.textContent ?? '')
  return plain(found.join(' '))
}
const cards = () =>
  Object.fromEntries(parts('recipe-card').map((card) => [plain(card.get('dt').text()), plain(card.get('dd').text())]))
const headings = () => wrapper!.findAll('h2').map((heading) => heading.text())
const dialog = () => document.querySelector<HTMLElement>('[role="alertdialog"], [role="dialog"]')
const dialogButton = (label: string) => [...dialog()!.querySelectorAll('button')].find((node) => node.textContent?.trim() === label)
const button = (label: string) => wrapper!.findAll('button').find((node) => node.text() === label)

async function openMenu() {
  await wrapper!.get(`button[aria-label^="Ações para"]`).trigger('keydown', { key: 'Enter' })
  await new Promise((resolve) => setTimeout(resolve, 0))
  return [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
}

async function choose(label: string) {
  const item = (await openMenu()).find((node) => node.textContent?.trim() === label)!
  item.click()
  await flushPromises()
  await new Promise((resolve) => setTimeout(resolve, 0))
}

beforeEach(() => {
  setActivePinia(createPinia())
  takeNotice()
  vi.spyOn(recipesService, 'getRecipe').mockResolvedValue(DISH)
  vi.spyOn(recipesService, 'getHistory').mockResolvedValue(historyPage([{ changes: { menu_price: { from: '40.00', to: '42.00' } } }]))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('RecipeDetailView', () => {
  it('shows a dish to the admin: header, cards, composition, margin and history (case 1)', async () => {
    await mountDetail()

    expect(wrapper!.get('h1').text()).toBe('Risoto de Cogumelos')
    expect(plain(part('support-line').text())).toBe('REC-018 · Massas')
    expect(words(part('badges').element)).toBe('Ativa Prato Lucrativo')
    expect(cards()).toEqual({
      'Custo do prato (CMV)': 'R$ 7,73',
      'Preço de venda': 'R$ 42,00',
      'CMV %': '18,4%',
      'Margem de lucro': '69,0%',
    })
    expect(headings()).toEqual(['Composição', 'Modo de preparo', 'Custos e preço', 'Descrição', 'Histórico de alterações'])

    const row = wrapper!.get('tbody tr').findAll('td').map((cell) => plain(cell.text()))
    expect(row).toEqual(['Arroz Arbóreo', '120', '105', '1,14', 'g', 'R$ 1,48'])
    expect(words(part('composition-total').element)).toBe('Custo dos insumos R$ 7,73')
    expect(parts('step').map((step) => words(step.element))).toEqual(['1 Refogar o arroz.', '2 Juntar o molho.'])
    expect(plain(part('prep-time').text())).toBe('Tempo de preparo: 1 h 10 min')
    expect(parts('cost-line').map((cost) => words(cost.element))).toEqual([
      'Custo dos insumos R$ 7,73',
      'Mão de obra R$ 3,50',
      'Gastos adicionais R$ 1,80',
      'Custo total R$ 13,03',
      'Preço sugerido (markup 2,8x) R$ 36,48',
    ])
    expect(part('margin-value').text()).toBe('69,0%')
    expect(text()).toContain('Cremoso e trufado.')
    expect(text()).toContain('Bowl Porcelana 500ml')
    expect(plain(part('history-entry').text())).toContain('Preço de venda: R$ 40,00 → R$ 42,00')
    // Reading only: nothing to type
    expect(wrapper!.find('input, textarea, form').exists()).toBe(false)
  })

  it('shows the old other fees as a part of the total', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...DISH, financials: { ...FINANCIALS, other_fees: '1.20', consolidated_cost: '14.23' } })
    await mountDetail()

    expect(parts('cost-line').map((cost) => words(cost.element))).toContain('Outros valores R$ 1,20')
  })

  it('links the ingredients: the stock of a bought one, the recipe of a preparation, in the same tab', async () => {
    await mountDetail()

    const links = wrapper!.findAll('tbody a')
    expect(links.map((link) => link.attributes('href'))).toEqual([
      '/estoque/insumos/33333331-3333-4333-8333-333333333333',
      `/fichas-tecnicas/${MOLHO_ID}`,
    ])
    expect(links[1]!.attributes('target')).toBeUndefined()

    // The same page for another recipe: it reads the new one
    vi.mocked(recipesService.getRecipe).mockResolvedValue(PREPARATION)
    await links[1]!.trigger('click')
    await flushPromises()
    expect(wrapper!.get('h1').text()).toBe('Molho Rústico')
    expect(recipesService.getHistory).toHaveBeenLastCalledWith(MOLHO_ID, 1)
  })

  it('shows a preparation: yield, costs, shelf life and the link to its item (case 2)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(PREPARATION)
    await mountDetail()

    expect(words(part('badges').element)).toBe('Ativa Preparo')
    expect(cards()).toEqual({
      'Custo total': 'R$ 35,49',
      Rendimento: '2,5 kg',
      'Custo por unidade': 'R$ 14,20 / kg',
      'Custo por porção': 'R$ 3,55',
    })
    expect(text()).toContain('10 porções de 0,25 kg')
    expect(parts('shelf-life').map((life) => words(life.element))).toEqual([
      'Refrigerado até 4 °C Padrão 3 dias',
      'Quente até 4 °C · modo inativo 4 horas',
    ])
    expect(part('stock-link').attributes('href')).toBe(`/estoque/insumos/${ITEM_ID}`)
    expect(parts('cost-line').map((cost) => words(cost.element))).toEqual([
      'Custo dos insumos R$ 30,49',
      'Mão de obra do lote R$ 5,00',
      'Perdas R$ 0,00',
      'Custo total R$ 35,49',
    ])
    expect(part('margin-bar').exists()).toBe(false)
    expect(text()).toContain('Nenhum passo cadastrado.')
    expect(headings()).not.toContain('Descrição')
  })

  it('tells what is missing when an ingredient has no cost (case 3)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue({
      ...DISH,
      missing_cost: true,
      items: [line(1, 'Farinha Panko', { missing_cost: true, cost: '0.00' }), DISH.items[1]!],
      financials: { ...FINANCIALS, suggested_price: null, profit: null, margin_percent: null, margin_band: null, cmv_percent: null, health: null },
    })
    await mountDetail()

    expect(words(part('badges').element)).toBe('Ativa Prato Custo incompleto')
    expect(plain(part('missing-costs').text())).toContain('Falta o custo de Farinha Panko.')
    expect(cards()).toMatchObject({ 'CMV %': '—', 'Margem de lucro': '—' })
    expect(part('margin-message').text()).toContain('Complete os custos')
    expect(part('line-detail').text()).toBe('Sem custo registrado')
  })

  it('gives the cook the recipe without actions, values, health, history nor the stock (case 4)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(forCook(DISH))
    await mountDetail('cook')

    expect(words(part('badges').element)).toBe('Ativa Prato')
    expect(parts('recipe-card')).toHaveLength(0)
    expect(text()).not.toContain('R$')
    expect(text()).not.toMatch(/CMV|Custo|Histórico/)
    expect(wrapper!.findAll('button').map((node) => node.text())).toEqual(['Voltar para Fichas Técnicas'])
    expect(recipesService.getHistory).not.toHaveBeenCalled()
    // Only the preparation opens: the cook has no Estoque
    expect(wrapper!.findAll('tbody a').map((link) => link.attributes('href'))).toEqual([`/fichas-tecnicas/${MOLHO_ID}`])
    expect(text()).toContain('Refogar o arroz.')
    expect(text()).toContain('Bowl Porcelana 500ml')
  })

  it('keeps the yield, the portions and the shelf life of a preparation for the cook (case 4)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...forCook(PREPARATION), missing_cost: true })
    await mountDetail('cook')

    expect(cards()).toEqual({ Rendimento: '2,5 kg' })
    expect(text()).toContain('10 porções de 0,25 kg')
    expect(parts('shelf-life')).toHaveLength(2)
    expect(part('stock-link').exists()).toBe(false)
    expect(text()).not.toMatch(/[Cc]usto/)
  })

  it('edits, duplicates and deletes from the page; the menu does not repeat the page itself (case 7)', async () => {
    await mountDetail()

    const items = await openMenu()
    expect(items.map((item) => item.textContent?.trim())).toEqual(['Duplicar', 'Inativar', 'Excluir'])
    items[0]!.click()
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe(`/fichas-tecnicas/nova?copiar=${RECIPE_ID}`)
  })

  it('opens the edition', async () => {
    await mountDetail('stockist')
    await button('Editar')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe(`/fichas-tecnicas/${RECIPE_ID}/editar`)
  })

  it('does not offer the deletion to a stockist (case 11)', async () => {
    await mountDetail('stockist')

    expect((await openMenu()).map((item) => item.textContent?.trim())).toEqual(['Duplicar', 'Inativar'])
  })

  it('names the recipes that use a preparation before deactivating it (case 7)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(PREPARATION)
    vi.spyOn(recipesService, 'getUsages').mockResolvedValue({
      total: 1,
      recipes: [{ id: RECIPE_ID, code: 'REC-018', name: 'Risoto de Cogumelos', recipe_type: 'final_dish' }],
    })
    const patch = vi.spyOn(recipesService, 'setRecipeStatus').mockResolvedValue({ ...PREPARATION, is_active: false })
    await mountDetail('admin', MOLHO_ID)
    await choose('Inativar')
    expect(dialog()!.textContent).toContain('Risoto de Cogumelos')

    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...PREPARATION, is_active: false })
    dialogButton('Inativar')!.click()
    await flushPromises()
    expect(patch).toHaveBeenCalledWith(MOLHO_ID, false)
    expect(text()).toContain('Ficha inativada.')
    expect(words(part('badges').element)).toBe('Inativa Preparo')
  })

  it('reactivates from the notice of an inactive recipe (case 7)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...DISH, is_active: false })
    const patch = vi.spyOn(recipesService, 'setRecipeStatus').mockResolvedValue(DISH)
    await mountDetail()
    expect(text()).toContain('Esta ficha está inativa. Ela não entra nos indicadores de Fichas Técnicas.')

    vi.mocked(recipesService.getRecipe).mockResolvedValue(DISH)
    await button('Reativar')!.trigger('click')
    await flushPromises()
    expect(patch).toHaveBeenCalledWith(RECIPE_ID, true)
    expect(text()).toContain('Ficha reativada.')
    expect(part('inactive').exists()).toBe(false)
  })

  it('deletes after the question and goes back to the list with a notice (case 8)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(PREPARATION)
    const remove = vi.spyOn(recipesService, 'deleteRecipe').mockResolvedValue()
    await mountDetail('admin', MOLHO_ID)
    const reads = vi.mocked(recipesService.getRecipe).mock.calls.length
    await choose('Excluir')

    expect(dialog()!.textContent).toContain('Excluir Molho Rústico?')
    expect(dialog()!.textContent).toContain('A ficha é apagada e não há como desfazer.')
    expect(dialog()!.textContent).toContain('O insumo Molho Rústico e o saldo inicial dele saem do Estoque.')
    dialogButton('Excluir')!.click()
    await flushPromises()

    expect(remove).toHaveBeenCalledWith(MOLHO_ID)
    expect(router.currentRoute.value.name).toBe('fichas-tecnicas-visao-geral')
    expect(takeNotice()).toEqual({ message: 'Ficha excluída.', tone: 'success' })
    // Nobody asks for a recipe that is gone
    expect(recipesService.getRecipe).toHaveBeenCalledTimes(reads)
  })

  it('does not speak of the stock when deleting a dish (case 8)', async () => {
    await mountDetail()
    await choose('Excluir')

    expect(dialog()!.textContent).not.toContain('Estoque')
  })

  it('turns a refusal into "Não dá para excluir" with "Inativar" (case 9)', async () => {
    vi.spyOn(recipesService, 'deleteRecipe').mockRejectedValue(new ApiError(409, 'RECIPE_IN_USE', 'Este prato já entrou em vendas.'))
    await mountDetail()
    await choose('Excluir')
    dialogButton('Excluir')!.click()
    await flushPromises()

    expect(dialog()!.textContent).toContain('Não dá para excluir')
    expect(dialog()!.textContent).toContain('Este prato já entrou em vendas.')
    dialogButton('Inativar')!.click()
    await flushPromises()
    await vi.waitFor(() => expect(dialog()!.textContent).toContain('Inativar ficha?'))
  })

  it('only closes the refusal of a recipe already inactive (case 9)', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...DISH, is_active: false })
    vi.spyOn(recipesService, 'deleteRecipe').mockRejectedValue(new ApiError(409, 'RECIPE_IN_USE', 'Este prato já entrou em vendas.'))
    await mountDetail()
    await choose('Excluir')
    dialogButton('Excluir')!.click()
    await flushPromises()

    expect([...dialog()!.querySelectorAll('button')].map((node) => node.textContent?.trim()).filter(Boolean)).toEqual(['Fechar'])
  })

  it('goes back to the list when the recipe was already gone (case 10)', async () => {
    vi.spyOn(recipesService, 'deleteRecipe').mockRejectedValue(new ApiError(404, 'RECIPE_NOT_FOUND', 'Não encontrada.'))
    await mountDetail()
    await choose('Excluir')
    dialogButton('Excluir')!.click()
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('fichas-tecnicas-visao-geral')
    expect(takeNotice()).toEqual({ message: 'Esta ficha técnica não existe mais. A lista foi atualizada.', tone: 'danger' })
  })

  it('pages the history (case 12)', async () => {
    vi.mocked(recipesService.getHistory).mockResolvedValue(historyPage([{}], 21))
    await mountDetail()
    await wrapper!.get('nav[aria-label="Paginação do histórico"] button[aria-label*="róxima"]').trigger('click')
    await flushPromises()

    expect(recipesService.getHistory).toHaveBeenLastCalledWith(RECIPE_ID, 2)
  })

  it('tells since when there is a history, when it is empty (case 12)', async () => {
    vi.mocked(recipesService.getHistory).mockResolvedValue(historyPage([]))
    await mountDetail()

    expect(text()).toContain('Nenhuma alteração registrada ainda. O histórico começou em 30/12/2026.')
  })

  it('tries the history again without losing the recipe (case 12)', async () => {
    vi.mocked(recipesService.getHistory).mockRejectedValueOnce(new ApiError(500, 'INTERNAL_ERROR', 'Erro inesperado.'))
    await mountDetail()
    expect(wrapper!.get('h1').text()).toBe('Risoto de Cogumelos')
    expect(text()).toContain('Erro inesperado.')

    await button('Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(parts('history-entry')).toHaveLength(1)
  })

  it('shows the notice of the page left behind (case 6)', async () => {
    handNotice({ message: 'Alterações salvas.', tone: 'success' })
    await mountDetail()

    expect(text()).toContain('Alterações salvas.')
  })

  it('says a recipe was not found (case 15)', async () => {
    vi.mocked(recipesService.getRecipe).mockRejectedValue(new ApiError(404, 'RECIPE_NOT_FOUND', 'Ficha técnica não encontrada.'))
    await mountDetail()

    expect(wrapper!.get('h1').text()).toBe('Ficha técnica não encontrada.')
    expect(text()).toContain('Ela pode ter sido excluída ou não pertencer a este restaurante.')
  })

  it('waits and tries again (case 15)', async () => {
    let fail!: (error: Error) => void
    vi.mocked(recipesService.getRecipe).mockReturnValueOnce(new Promise((_, reject) => (fail = reject)))
    await mountDetail()
    expect(wrapper!.get('[aria-busy="true"] h1').text()).toBe('Carregando ficha técnica')

    fail(new ApiError(500, 'INTERNAL_ERROR', 'Erro inesperado.'))
    await flushPromises()
    expect(wrapper!.get('h1').text()).toBe('Não foi possível carregar a ficha técnica')
    await button('Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.get('h1').text()).toBe('Risoto de Cogumelos')
  })
})

describe('RecipeDetailView of a dish with several portions (Tech-spec 38 · case 13)', () => {
  const OF_FOUR: Recipe = { ...DISH, portions: 4 }
  const VALUES = { labor_cost: '3.50', additional_costs: '1.80', other_fees: '0.00', cost_per_dish: '3.26' }
  const PREVIEW: SingleDishPreview = { portions: 4, items: [], before: VALUES, after: VALUES }
  const asks = () => part('single-dish-notice')

  beforeEach(() => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(OF_FOUR)
    vi.spyOn(recipesService, 'previewSingleDish').mockResolvedValue(PREVIEW)
  })

  async function answer(label: string, confirm: string) {
    await button(label)!.trigger('click')
    await flushPromises()
    dialogButton(confirm)!.click()
    await flushPromises()
  }

  it.each(['admin', 'stockist'] as const)('asks the %s, before the missing cost', async (role) => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue({
      ...OF_FOUR,
      missing_cost: true,
      items: [{ ...OF_FOUR.items[0]!, missing_cost: true }],
    })
    await mountDetail(role)

    expect(asks().text()).toContain('Esta ficha está com 4 porções')
    // Nothing is typed on this page: the answers are never locked
    expect(button('São de 4: dividir por 4')!.attributes('disabled')).toBeUndefined()
    expect(asks().element.compareDocumentPosition(part('missing-costs').element)).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
  })

  it.each(['São de 4: dividir por 4', 'Já são de 1 prato'])('shows the converted recipe and its new entry: %s', async (label) => {
    const divide = label !== 'Já são de 1 prato'
    vi.spyOn(recipesService, 'applySingleDish').mockResolvedValue({
      ...DISH,
      items: [{ ...DISH.items[0]!, gross_quantity: '30.000' }, DISH.items[1]!],
    })
    await mountDetail()
    vi.mocked(recipesService.getHistory).mockResolvedValue(
      historyPage([{ action: 'single_dish', changes: { portions: { from: 4, to: 1 } } }]),
    )
    await answer(label, divide ? 'Dividir por 4' : 'Confirmar')

    expect(recipesService.applySingleDish).toHaveBeenCalledWith(RECIPE_ID, {
      mode: divide ? 'divide' : 'keep',
      portions: 4,
      merge_other_fees: false,
    })
    expect(asks().exists()).toBe(false)
    expect(text()).toContain(divide ? 'Ficha dividida por 4.' : 'Ficha corrigida para 1 prato.')
    expect(wrapper!.get('tbody').text()).toContain('30')
    expect(text()).toContain('Porções: 4 → 1')
    expect(document.activeElement?.id).toBe('recipe-detail-title')
  })

  it('reloads a recipe changed by someone else and says so', async () => {
    const message = 'Esta ficha mudou. Abra de novo para ver como está.'
    vi.spyOn(recipesService, 'applySingleDish').mockRejectedValue(new ApiError(409, 'RECIPE_PORTIONS_CHANGED', message))
    await mountDetail()
    await button('São de 4: dividir por 4')!.trigger('click')
    await flushPromises()
    vi.mocked(recipesService.getRecipe).mockResolvedValue({ ...DISH, name: 'Risoto de Funghi' })
    dialogButton('Dividir por 4')!.click()
    await flushPromises()

    expect(text()).toContain(message)
    expect(asks().exists()).toBe(false)
    expect(wrapper!.get('h1').text()).toBe('Risoto de Funghi')
    // What the other person did is in the history too
    expect(recipesService.getHistory).toHaveBeenCalledTimes(2)
    expect(document.activeElement?.id).toBe('recipe-detail-title')
  })

  it('shows the missing page when the recipe is gone', async () => {
    const gone = new ApiError(404, 'RECIPE_NOT_FOUND', 'Ficha técnica não encontrada.')
    vi.mocked(recipesService.previewSingleDish).mockRejectedValue(gone)
    await mountDetail()
    vi.mocked(recipesService.getRecipe).mockRejectedValue(gone)
    await button('São de 4: dividir por 4')!.trigger('click')
    await flushPromises()

    expect(wrapper!.get('h1').text()).toBe('Ficha técnica não encontrada.')
  })

  it('does not ask the cook, nor for one portion, nor for a preparation of ten', async () => {
    vi.mocked(recipesService.getRecipe).mockResolvedValue(forCook(OF_FOUR))
    await mountDetail('cook')
    expect(wrapper!.get('h1').text()).toBe('Risoto de Cogumelos')
    expect(asks().exists()).toBe(false)
    wrapper!.unmount()

    vi.mocked(recipesService.getRecipe).mockResolvedValue(DISH)
    await mountDetail()
    expect(asks().exists()).toBe(false)
    wrapper!.unmount()

    vi.mocked(recipesService.getRecipe).mockResolvedValue(PREPARATION)
    await mountDetail()
    expect(asks().exists()).toBe(false)
  })
})
