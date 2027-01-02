import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { DOMWrapper, enableAutoUnmount, flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'
import { SIDEBAR_CONTEXT } from '@/shared/layout/MainLayout/useSidebar'

import { ADD_ITEM_ROUTE_NAME, INVENTORY_ITEM_ROUTE_NAME, INVENTORY_OVERVIEW_ROUTE_NAME, recipeKeys } from '../constants'
import { recipeImportService } from '../import-service'
import { RECIPE_CATEGORIES_ROUTE_NAME, RECIPE_IMPORT_ROUTE_NAME, RECIPE_ROUTE_NAME, RECIPES_OVERVIEW_ROUTE_NAME } from '../route'
import type { ImportDish, ImportProduction, RecipeImportPreview, RecipeImportResult } from '../types'
import { PREVIEW, RESULT } from './import-recipes.fixture'
import ImportRecipesView from './ImportRecipesView.vue'

vi.mock('../import-service', () => ({ recipeImportService: { template: vi.fn(), preview: vi.fn(), confirm: vi.fn() } }))
const service = vi.mocked(recipeImportService)

enableAutoUnmount(afterEach)

const copy = <T>(value: T): T => structuredClone(value)
const xlsx = (name = 'fichas.xlsx', size = 2048) => new File([new Uint8Array(size)], name)

let router: Router
let queryClient: QueryClient
let wrapper: VueWrapper
const drawerOpen = ref(false)

beforeEach(() => {
  document.body.innerHTML = ''
  vi.resetAllMocks()
  vi.spyOn(window, 'scrollTo').mockImplementation(() => undefined) // jsdom has none
  service.preview.mockResolvedValue(copy(PREVIEW))
  service.confirm.mockResolvedValue(copy(RESULT))
  service.template.mockResolvedValue(new Blob(['x']))
})
afterEach(() => vi.unstubAllGlobals())

async function open(role: Role = 'admin'): Promise<void> {
  setActivePinia(createPinia())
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
      { path: '/fichas-tecnicas/importar', name: RECIPE_IMPORT_ROUTE_NAME, component: ImportRecipesView },
      { path: '/fichas-tecnicas/categorias', name: RECIPE_CATEGORIES_ROUTE_NAME, component: page },
      { path: '/fichas-tecnicas', name: RECIPES_OVERVIEW_ROUTE_NAME, component: page },
      { path: '/fichas-tecnicas/:recipeId', name: RECIPE_ROUTE_NAME, component: page },
      { path: '/estoque', name: INVENTORY_OVERVIEW_ROUTE_NAME, component: page },
      { path: '/estoque/insumos/novo', name: ADD_ITEM_ROUTE_NAME, component: page },
      { path: '/estoque/insumos/:itemId', name: INVENTORY_ITEM_ROUTE_NAME, component: page },
    ],
  })
  await router.push('/fichas-tecnicas/importar')
  queryClient = new QueryClient()
  // Rendered by a RouterView, so onBeforeRouteLeave works
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(RouterView)) }, {
    attachTo: document.body,
    global: {
      plugins: [[VueQueryPlugin, { queryClient }], router],
      provide: { [SIDEBAR_CONTEXT as symbol]: { isDesktop: ref(false), collapsed: ref(false), drawerOpen, toggle: () => {} } },
    },
  })
  await flushPromises()
}

async function send(file = xlsx()): Promise<void> {
  await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [file] } })
  await flushPromises()
  await flushPromises()
}

async function openWith(preview: RecipeImportPreview = copy(PREVIEW), role: Role = 'admin'): Promise<void> {
  service.preview.mockResolvedValue(preview)
  await open(role)
  await send()
}

const text = () => wrapper.text().replace(/\s+/g, ' ')
const clean = (node: { text(): string }) => node.text().replace(/\s+/g, ' ')
const buttons = () => wrapper.findAll('button')
const button = (label: string) => {
  const found = buttons().find((node) => clean(node) === label)
  if (!found) throw new Error(`no button "${label}": ${buttons().map(clean).join(' | ')}`)
  return found
}
const hasButton = (label: string) => buttons().some((node) => clean(node) === label)
const row = (id: number) => wrapper.get(`tr[data-key="${id}"], li[data-key="${id}"]`)
/** The whole cell: the reason is only in the detail (finding 18). */
const situation = (id: number) => row(id).findAll('td').map(clean).find((cell) => /^(Pront|Com |Já )/.test(cell))
const box = (id: number) => row(id).get<HTMLInputElement>('input[type="checkbox"]')
const checked = () => wrapper.findAll<HTMLInputElement>('input[type="checkbox"]').filter((node) => node.element.checked).length
const bar = () => clean(wrapper.get('[data-part="status"]'))
const tab = async (label: string) => {
  await wrapper.findAll('[role="radio"]').find((node) => node.text().startsWith(label))!.trigger('click')
  await flushPromises()
}
const filter = async (value: string | null) => {
  wrapper.getComponent({ name: 'BaseSelect' }).vm.$emit('update:modelValue', value)
  await flushPromises()
}
/** Opens the detail of a row and gives it back. */
const detail = async (id: number) => {
  await wrapper.get(`[data-open="${id}"]`).trigger('click')
  return row(id).element.nextElementSibling!.textContent!.replace(/\s+/g, ' ')
}
const dialog = () => new DOMWrapper(document.body).get('[role="alertdialog"]')
const dialogButton = (label: string) => dialog().findAll('button').find((node) => node.text() === label)!
const save = async (label = 'Cadastrar 8 fichas') => {
  await button(label).trigger('click')
  await flushPromises()
  await dialogButton(label).trigger('click')
  await flushPromises()
}
const link = (label: string) => wrapper.findAll('a').find((node) => clean(node).startsWith(label))!
/** Only the productions and dishes given; ids stay. */
const only = (productions: ImportProduction[], dishes: ImportDish[], more: Partial<RecipeImportPreview> = {}): RecipeImportPreview => ({
  ...copy(PREVIEW), productions, dishes, missing_items: [], unassigned: [], ...more,
})
const [SAUCE, BOLOGNESE, , PESTO] = PREVIEW.productions as [ImportProduction, ImportProduction, ImportProduction, ImportProduction]
const dishOf = (id: number) => PREVIEW.dishes.find((recipe) => recipe.id === id)!

describe('sending the file', () => {
  it('shows the guide, and downloads the model (case 13)', async () => {
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
      expect(this.download).toBe('modelo-fichas-tecnicas.xlsx')
    })
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:x', revokeObjectURL: () => undefined }))
    await open()

    for (const expected of [
      'Importar fichas técnicas',
      'Cadastre pratos e preparos de uma vez. Baixe o modelo, preencha no Excel e confira tudo aqui antes de cadastrar.',
      '1. Baixe e preencha o modelo',
      'O modelo já vem com os insumos, as categorias e os modos de conservação ativos da sua empresa.',
      'Molhos, massas e bases, com o lote inteiro', 'O que é vendido ao cliente, com o preço', 'O que vai em cada ficha',
      'Como cada preparo é guardado', '2. Envie o arquivo preenchido',
      'Nada é cadastrado agora: primeiro você confere ficha por ficha.', 'Arraste o arquivo aqui ou escolha no computador',
      'Até 5 MB e 200 fichas, só no modelo do RistoApp em Excel (.xlsx).',
      'A importação só cadastra fichas novas. As que já existem são ignoradas, e insumos que faltam precisam ser cadastrados antes no Estoque.',
    ]) expect(text()).toContain(expected)
    expect(wrapper.get('input[type="file"]').attributes('accept')).toBe('.xlsx')

    await button('Baixar modelo Excel').trigger('click')
    await flushPromises()
    expect(click).toHaveBeenCalledOnce()

    service.template.mockRejectedValue(new Error('offline'))
    await button('Baixar modelo Excel').trigger('click')
    await flushPromises()
    expect(wrapper.get('[role="alert"]').text()).toBe('Não foi possível baixar o modelo Excel. Tente novamente.')
  })

  it('refuses another format and a file above 5 MB without calling the API (case 14)', async () => {
    await open()

    await send(xlsx('fichas.csv'))
    expect(wrapper.get('[role="alert"]').text()).toBe('Envie um arquivo Excel (.xlsx) no modelo do RistoApp.')
    await send(xlsx('fichas.xlsx', 6 * 1024 * 1024))
    expect(wrapper.get('[role="alert"]').text()).toBe('O arquivo excede o limite de 5 MB.')
    expect(service.preview).not.toHaveBeenCalled()
  })

  it('sends a copy in memory, so saving the file in Excel does not break the next check (case 15)', async () => {
    const chosen = xlsx('Fichas.XLSX')
    await open()
    await send(chosen)

    const sent = service.preview.mock.calls[0]![0]
    expect(sent).not.toBe(chosen)
    expect([sent.name, sent.size]).toEqual(['Fichas.XLSX', 2048])
  })

  it('says it is reading', async () => {
    service.preview.mockReturnValue(new Promise(() => {}))
    await open()
    await send()

    expect(text()).toContain('Lendo o arquivo e conferindo as fichas…')
  })
})

describe('preview', () => {
  it('counts the file, the cards and the tabs (case 16)', async () => {
    await openWith()

    expect(text()).toContain('Arquivo de fichas técnicas')
    expect(text()).toContain('2 KB · Excel · 4 preparos e 8 pratos')
    const cards = wrapper.findAll('[aria-label="Situação das fichas do arquivo"] li').map(clean)
    expect(cards).toEqual([
      'Prontas6 Já marcadas para cadastrar', 'Com aviso2 Entram, mas vale conferir', 'Com erro3 Não entram: corrija no Excel',
      'Já cadastrada1 Será ignorada',
    ].map((card) => expect.stringMatching(new RegExp(card.replace(/([0-9]) /, '$1 ?')))))
    expect(wrapper.findAll('[role="radio"]').map(clean)).toEqual(['Preparos (4)', 'Pratos (8)'])
    expect(wrapper.findAll('tbody tr')).toHaveLength(4)
    expect(text()).toContain('Exibindo 1 a 4 de 4 preparos')
  })

  it('opens on the dishes without productions (case 16)', async () => {
    await openWith(only([], [dishOf(7), dishOf(12)]))

    expect(wrapper.get('[role="radio"][data-state="checked"]').text()).toBe('Pratos (2)')
    expect(text()).toContain('2 KB · Excel · 2 pratos')
    expect(bar()).toBe('2 fichas marcadas: 2 pratos')
  })

  it('starts with everything that can enter marked (case 17)', async () => {
    await openWith()

    expect(checked()).toBe(3)
    expect(row(4).find('input').exists()).toBe(false)
    expect(bar()).toBe('8 fichas marcadas: 3 preparos e 5 pratos')
    expect(hasButton('Cadastrar 8 fichas')).toBe(true)
    await tab('Pratos')
    expect(checked()).toBe(5)
  })

  it('shows a production with its yield, periods and stock limits (case 18)', async () => {
    await openWith()

    expect(clean(row(1))).toContain('Molho de Tomate RústicoBases, Molhos & Caldos')
    expect(clean(row(1))).toContain('8 kg40 porções')
    expect(clean(row(1))).toMatch(/Refrigerado, 3 dias ?Congelado, 90 dias/)
    expect(clean(row(2))).toContain('4 insumos1 preparo do arquivo')
    expect(clean(row(4))).toContain('2 kg1 porção')
    expect(clean(row(2))).toMatch(/Pronto(?!s)/)
    const opened = await detail(2)
    expect(opened).toMatch(/Mão de obra do lote ?R\$ 0,00/)
    expect(opened).toMatch(/Estoque mínimo ?Definir depois/)
    expect(opened).toContain('Bruta')
    expect(opened).not.toContain('Na planilha')
    expect(await detail(1)).toMatch(/Estoque máximo ?10 kg/)
  })

  it('shows the numbers of one dish when the recipe makes 8 (case 19)', async () => {
    await openWith()
    await tab('Pratos')

    expect(clean(row(6))).toContain('8 pratosdividido por 8')
    const opened = await detail(6)
    expect(opened).toContain('A ficha rende 8 pratos. O RistoApp dividiu quantidades e custos por 8 para cadastrar a ficha de 1 prato.')
    expect(opened).toMatch(/Massa Fresca de Ovos ?Do arquivo ?1,2 kg ?0,150 kg ?0,150 kg ?1,00/)
    expect(opened).toMatch(/Mussarela ?800 g ?100 g ?100 g ?1,00/)
    expect(opened).toMatch(/Mão de obra ?R\$ 5,00 ?R\$ 40,00 na planilha/)
    expect(opened).toMatch(/Gastos adicionais ?R\$ 2,00 ?R\$ 16,00 na planilha/)
    expect(opened).toMatch(/Markup ?2,80 ?padrão do sistema/)
    expect(opened).toMatch(/Preço de venda ?R\$ 68,00 ?de 1 prato, não é dividido/)
  })

  it('shows a recipe of one dish without the division (case 20)', async () => {
    await openWith()
    await tab('Pratos')

    const opened = await detail(5)
    expect(opened).not.toMatch(/Na planilha|na planilha|dividiu|padrão do sistema|não é dividido/)
    expect(opened).toMatch(/Parmesão ?15 g ?15 g ?1,00/)
    expect(clean(row(5))).toContain('Tagliatelle à BolonhesaMassas')
  })

  it('lists every error with sheet, lines and field (case 21)', async () => {
    const pesto = copy(PESTO)
    pesto.errors.push({ sheet: 'Insumos', lines: [12, 19], field: null, message: 'A composição passa do limite.' })
    await openWith(only([pesto], []))

    expect(situation(4)).toBe('Com erro')
    const opened = await detail(4)
    expect(opened).toContain('O que corrigir na planilha')
    expect(opened).toMatch(/Preparos, linha 8 ?Categoria ?“Molhos” não existe no grupo Preparos\./)
    expect(opened).toMatch(/Conservação, linha 10 ?Prazo ?Refrigerado aceita até 5 dias\. A planilha tem 10 dias\./)
    expect(opened).toMatch(/Insumos, linhas 12 e 19 ?A composição passa do limite\./)
    expect(opened).not.toContain('Fator')
  })

  it('explains the blocks and leads to the production (case 22)', async () => {
    const [gnocchi, risotto] = [copy(dishOf(8)), copy(dishOf(9))]
    risotto.blocked_by = [{ id: 2, name: 'Molho Bolonhesa', line: 40, error_count: 0 }, { id: 4, name: 'Pesto Genovês', line: 41, error_count: 1 }]
    await openWith(only([SAUCE, PESTO], [gnocchi, risotto]))
    await tab('Pratos')

    for (const id of [8, 9]) expect(situation(id)).toBe('Com erro')
    const blocked = await detail(8)
    expect(blocked).toContain('Por que não pode entrar')
    expect(blocked).toMatch(/Preparo Pesto Genovês ?Usado na linha 36 de Insumos/)
    expect(blocked).toContain('Este preparo tem 3 erros. Corrija o preparo e o prato fica pronto junto.')
    const both = await detail(9)
    expect(both).toContain('Este preparo usa outro que tem erro. Corrija o outro primeiro.')
    expect(both).toContain('Este preparo tem 1 erro. Corrija o preparo também.')

    await filter('error')
    await wrapper.findAll('button').find((node) => node.text() === 'Ver Pesto Genovês na aba Preparos')!.trigger('click')
    await flushPromises()
    expect(wrapper.get('[role="radio"][data-state="checked"]').text()).toBe('Preparos (2)')
    expect(row(4).element.nextElementSibling!.textContent).toContain('O que corrigir na planilha')
    expect(document.activeElement?.getAttribute('data-open')).toBe('4')
  })

  it('says how many productions with an error a recipe uses, and speaks of a production (case 22)', async () => {
    const sauce = copy(BOLOGNESE)
    Object.assign(sauce, { status: 'error', blocked_by: [{ id: 4, name: 'Pesto', line: 7, error_count: 2 }, { id: 1, name: 'Base', line: 8, error_count: 0 }] })
    await openWith(only([sauce], []))

    expect(situation(2)).toBe('Com erro')
    expect(await detail(2)).toContain('Este preparo tem 2 erros. Corrija o preparo e este fica pronto junto.')
  })

  it('lists the warnings with sheet and lines (case 23)', async () => {
    await openWith()
    await tab('Pratos')

    expect(situation(7)).toBe('Com aviso')
    const opened = await detail(7)
    expect(opened).toMatch(/Markup ?2,80 ?padrão do sistema/) // told, but not a warning (finding 17)
    expect(opened).toContain('Insumos, linha 31 · Pão italiano não tem custo no Estoque.')
  })

  it('dims a registered recipe and opens it in another tab (case 24)', async () => {
    const inactive = copy(dishOf(11))
    inactive.id = 99
    inactive.existing!.is_active = false
    await openWith(only([], [dishOf(11), inactive]))

    expect(row(11).classes()).toContain('text-text-muted')
    expect(clean(row(11))).toContain('Já cadastrado')
    expect(clean(row(11))).not.toContain('Está inativa')
    expect(clean(row(99))).toContain('Está inativa')
    const anchor = row(11).get('a')
    expect(clean(anchor)).toBe('Abrir ficha(abre em nova aba)')
    expect(anchor.attributes('target')).toBe('_blank')
    expect(anchor.attributes('href')).toBe(`/fichas-tecnicas/${dishOf(11).existing!.id}`)
    expect(await detail(11)).toBe('Esta ficha já está no RistoApp e será ignorada.')
  })

  it('filters by status, with the footer and the button that follow (case 25)', async () => {
    await openWith()
    await tab('Pratos')

    await filter('error')
    expect(text()).toContain('Exibindo 1 a 2 de 2 pratos com erro')
    expect(hasButton('Desmarcar todas')).toBe(false)
    await filter('existing')
    expect(text()).toContain('Exibindo 1 a 1 de 1 prato já cadastrado')
    await tab('Preparos')
    expect(text()).toContain('Nenhum preparo já cadastrado.')
    await filter('ready')
    expect(text()).toContain('Exibindo 1 a 2 de 2 preparos prontos')

    await button('Desmarcar todas').trigger('click')
    expect(bar()).toBe('Nenhuma ficha marcada.')
    await button('Marcar todas').trigger('click')
    expect(bar()).toBe('8 fichas marcadas: 3 preparos e 5 pratos')
  })

  it('pages the recipes by 20 (case 25)', async () => {
    const many = Array.from({ length: 45 }, (_, index) => ({ ...copy(dishOf(12)), id: index + 1, name: `Prato ${index + 1}` }))
    await openWith(only([], many))

    expect(wrapper.findAll('tbody tr')).toHaveLength(20)
    expect(text()).toContain('Exibindo 1 a 20 de 45 pratos')
    wrapper.getComponent({ name: 'BasePagination' }).vm.$emit('update:page', 3)
    await flushPromises()
    expect(wrapper.findAll('tbody tr')).toHaveLength(5)
    await filter('ready')
    expect(text()).toContain('Exibindo 1 a 20 de 45 pratos prontos')
  })

  it('unmarks who uses a production, and gives it back (case 26)', async () => {
    await openWith()

    await box(3).setValue(false)
    const alert = () => clean(wrapper.get('[data-part="dragged"]'))
    expect(alert()).toContain('2 pratos foram desmarcados junto')
    expect(alert()).toContain('Tagliatelle à Bolonhesa e Lasanha da Casa dependem de Massa Fresca de Ovos, que ainda não existe no RistoApp.')
    expect(bar()).toBe('5 fichas marcadas: 2 preparos e 3 pratos')

    await button('Marcar de novo').trigger('click')
    expect(bar()).toBe('8 fichas marcadas: 3 preparos e 5 pratos')
    expect(wrapper.find('[data-part="dragged"]').exists()).toBe(false)

    await box(1).setValue(false)
    expect(alert()).toContain('4 fichas foram desmarcadas junto')
    expect(alert()).toContain('Molho Bolonhesa, Tagliatelle à Bolonhesa, Lasanha da Casa e mais 1 dependem de Molho de Tomate Rústico')
    await box(3).setValue(false)
    expect(wrapper.find('[data-part="dragged"]').exists()).toBe(false)
    await box(2).setValue(true)
    expect(bar()).toBe('4 fichas marcadas: 2 preparos e 2 pratos')
  })

  it('says one went along (case 26)', async () => {
    await openWith(only([SAUCE], [dishOf(10)]))

    await box(1).setValue(false)
    expect(clean(wrapper.get('[data-part="dragged"]'))).toContain('1 prato foi desmarcado junto')
    expect(clean(wrapper.get('[data-part="dragged"]'))).toContain('Filé à Parmegiana depende de Molho de Tomate Rústico')
  })

  it('lists the missing items (case 27)', async () => {
    await openWith()
    const alert = () => clean(wrapper.get('[data-part="missing-items"]'))

    expect(alert()).toContain('2 insumos da planilha não estão no Estoque')
    expect(alert()).toContain('Cadastre os que faltam e confira de novo. Não precisa enviar o arquivo outra vez.')
    expect(alert()).toMatch(/Pinoli ?Usado em Pesto Genovês ?Insumos, linha 20/)
    const add = link('Cadastrar insumo')
    expect([add.attributes('href'), add.attributes('target')]).toEqual(['/estoque/insumos/novo?nome=Pinoli', '_blank']) // finding 9

    await openWith(only([SAUCE], [], { missing_items: [{ name: 'Pinoli', recipes: ['A', 'B', 'C', 'D'], lines: [39, 44] }] }))
    expect(alert()).toContain('1 insumo da planilha não está no Estoque')
    expect(alert()).toContain('Cadastre o que falta e confira de novo.')
    expect(alert()).toMatch(/Usado em A, B e mais 2 ?Insumos, linhas 39 e 44/)

    const missing = Array.from({ length: 12 }, (_, index) => ({ name: `Insumo ${index + 1}`, recipes: ['A'], lines: [index] }))
    await openWith(only([SAUCE], [], { missing_items: missing }))
    expect(wrapper.findAll('[data-part="missing-items"] li')).toHaveLength(10)
    await button('Ver todos (12)').trigger('click')
    expect(wrapper.findAll('[data-part="missing-items"] li')).toHaveLength(12)
  })

  it('checks the same file again and keeps tab, filter and what was unmarked (case 28)', async () => {
    await openWith()
    await tab('Pratos')
    await filter('ready')
    await box(12).setValue(false)

    const fixed = copy(PREVIEW)
    Object.assign(fixed.productions[3]!, { status: 'ready', errors: [] })
    Object.assign(fixed.dishes[3]!, { status: 'ready', blocked_by: [] })
    fixed.missing_items = []
    service.preview.mockResolvedValue(fixed)
    await button('Conferir de novo').trigger('click')
    await flushPromises()

    expect(service.preview.mock.calls[1]![0]).toBe(service.preview.mock.calls[0]![0])
    expect(wrapper.get('[role="radio"][data-state="checked"]').text()).toBe('Pratos (8)')
    expect(text()).toContain('pratos prontos')
    expect(box(12).element.checked).toBe(false)
    expect(box(8).element.checked).toBe(true)
    expect(bar()).toBe('9 fichas marcadas: 4 preparos e 5 pratos')
    expect(wrapper.find('[data-part="missing-items"]').exists()).toBe(false)
  })

  it('lists the lines of no recipe, also in the dialog (case 29)', async () => {
    const unassigned = [
      { sheet: 'Insumos', lines: [40], field: 'Ficha', message: '“Lazanha” não está nas abas Preparos nem Pratos.' },
      { sheet: 'Conservação', lines: [9], field: 'Preparo', message: 'Escolha a ficha desta linha.' },
    ]
    await openWith({ ...copy(PREVIEW), unassigned })

    const alert = clean(wrapper.get('[data-part="unassigned"]'))
    expect(alert).toContain('2 linhas da planilha não entram em nenhuma ficha')
    expect(alert).toContain('Confira o nome da ficha nessas linhas. Se era um insumo, a ficha entra sem ele.')
    expect(alert).toContain('Insumos, linha 40 · “Lazanha” não está nas abas Preparos nem Pratos.')
    await button('Cadastrar 8 fichas').trigger('click')
    await flushPromises()
    expect(dialog().text()).toContain('2 linhas da planilha não entram em nenhuma ficha.')
  })

  it('links the category errors to the screen, for the admin only (case 30)', async () => {
    const dish = { ...copy(dishOf(9)), id: 20, errors: [{ sheet: 'Pratos', lines: [5], field: 'Categoria', message: 'x' }] }
    await openWith(only([PESTO], [dish]))
    await detail(4)
    expect(link('Abrir Categorias de Ficha').attributes('href')).toBe('/fichas-tecnicas/categorias?grupo=producao')
    await tab('Pratos')
    await detail(20)
    expect(link('Abrir Categorias de Ficha').attributes('href')).toBe('/fichas-tecnicas/categorias?grupo=pratos')

    await openWith(only([PESTO], []), 'stockist')
    await detail(4)
    expect(text()).not.toContain('Abrir Categorias de Ficha')
  })
})

describe('confirmation', () => {
  it('asks with the totals and sends only after the answer (case 31)', async () => {
    await openWith()
    await button('Cadastrar 8 fichas').trigger('click')
    await flushPromises()

    const asked = dialog().text().replace(/\s+/g, ' ')
    expect(asked).toContain('Cadastrar 8 fichas?')
    expect(asked).toContain('Vão entrar 3 preparos e 5 pratos. 2 fichas têm aviso.')
    expect(asked).toContain('Não há como desfazer a importação. Depois, cada ficha pode ser editada ou inativada.')
    expect(asked).not.toContain('nenhuma ficha')
    await dialogButton('Voltar').trigger('click')
    await flushPromises()
    expect(service.confirm).not.toHaveBeenCalled()

    await save()
    expect(service.confirm).toHaveBeenCalledWith(service.preview.mock.calls[0]![0], PREVIEW.file_hash, [1, 2, 3, 5, 6, 7, 10, 12])
  })

  it('locks the screen and the way out while it saves (case 32)', async () => {
    let answer!: (result: RecipeImportResult) => void
    service.confirm.mockReturnValue(new Promise((resolve) => (answer = resolve)))
    await openWith()
    await save()

    expect(bar()).toBe('Não feche esta página.')
    // The text stays beside the spinner, as in the frame: without an icon the button would hide it
    const saving = buttons().find((node) => clean(node).endsWith('Cadastrando 8 fichas'))!
    expect(saving.attributes('aria-busy')).toBe('true')
    expect(saving.find('.invisible').exists()).toBe(false)
    expect(box(1).element.disabled).toBe(true)
    for (const label of ['Cancelar', 'Voltar para Fichas Técnicas', 'Desmarcar todas', 'Trocar arquivo']) {
      expect(button(label).attributes('disabled'), label).toBeDefined()
    }
    await router.push('/fichas-tecnicas')
    expect(router.currentRoute.value.name).toBe(RECIPE_IMPORT_ROUTE_NAME)
    const leaving = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(leaving)
    expect(leaving.defaultPrevented).toBe(true)

    answer(copy(RESULT))
    await flushPromises()
    const free = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(free)
    expect(free.defaultPrevented).toBe(false)
    await router.push('/fichas-tecnicas')
    expect(router.currentRoute.value.name).toBe(RECIPES_OVERVIEW_ROUTE_NAME)
  })

  it('asks for a new check when the registrations changed (case 33)', async () => {
    service.confirm.mockRejectedValueOnce(new ApiError(409, 'IMPORT_CHANGED', 'mudou'))
    await openWith()
    await save()

    const alert = clean(wrapper.get('[data-part="confirm-failure"]'))
    expect(alert).toContain('Os cadastros mudaram desde a conferência')
    expect(alert).toContain('Nada foi cadastrado. Confira de novo para ver o que mudou.')
    expect(button('Cadastrar 8 fichas').attributes('disabled')).toBeDefined()

    await wrapper.get('[data-part="confirm-failure"] button').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-part="confirm-failure"]').exists()).toBe(false)
    expect(button('Cadastrar 8 fichas').attributes('disabled')).toBeUndefined()
  })

  it('never says nothing entered without an answer of the API (case 34)', async () => {
    const unknown = new AxiosError('Bad gateway')
    unknown.response = { status: 502, data: '<html>' } as AxiosResponse
    for (const cause of [new AxiosError('Network Error'), unknown]) {
      service.confirm.mockRejectedValueOnce(cause)
      await openWith()
      await save()
      const alert = clean(wrapper.get('[data-part="confirm-failure"]'))
      expect(alert).toContain('Não recebemos a resposta do cadastro')
      expect(alert).toContain('As fichas podem ter entrado. Confira de novo: as que entraram aparecem como já cadastradas.')
      expect(button('Cadastrar 8 fichas').attributes('disabled')).toBeDefined()
    }

    service.confirm.mockRejectedValueOnce(new ApiError(500, 'INTERNAL_ERROR', 'erro'))
    await openWith()
    await save()
    expect(clean(wrapper.get('[data-part="confirm-failure"]'))).toBe(
      'Não foi possível cadastrar agora, e nenhuma ficha entrou. Tente de novo.',
    )
    expect(button('Cadastrar 8 fichas').attributes('disabled')).toBeUndefined()
  })

  it('has a text and a way out for each error of the file (case 35)', async () => {
    const failing = async (error: ApiError) => {
      service.preview.mockReset().mockRejectedValue(error)
      await open()
      await send()
      return wrapper.get('[role="alert"], [role="status"]')
    }

    const model = await failing(new ApiError(422, 'IMPORT_TEMPLATE_INVALID', 'x'))
    expect(clean(model)).toContain('Este arquivo não está no modelo atual')
    expect(clean(model)).toContain('Baixe o modelo novo e copie os dados para ele. Nada foi cadastrado.')
    expect(clean(model.get('button'))).toBe('Baixar modelo Excel')
    await model.get('button').trigger('click')
    expect(service.template).toHaveBeenCalledOnce()

    const empty = await failing(new ApiError(422, 'IMPORT_EMPTY', 'Nenhuma ficha preenchida nas abas Preparos e Pratos.'))
    expect(empty.attributes('role')).toBe('status')
    expect(clean(empty)).toBe('Nenhuma ficha preenchida nas abas Preparos e Pratos.')

    const limit = 'O arquivo tem 240 fichas e o limite é 200. Divida em dois arquivos.'
    const many = await failing(new ApiError(422, 'IMPORT_TOO_MANY_RECIPES', limit))
    expect([many.attributes('role'), clean(many)]).toEqual(['alert', limit])

    const offline = await failing(new ApiError(0, 'NETWORK_ERROR', 'Não foi possível conectar ao servidor.'))
    expect(clean(offline)).toContain('Não foi possível conectar ao servidor.')
    expect(text()).toContain('fichas.xlsx')
    service.preview.mockResolvedValue(copy(PREVIEW))
    await button('Tentar de novo').trigger('click')
    await flushPromises()
    expect(text()).toContain('Conferência das fichas')
  })

  it('drops the old preview when the new file is refused (case 36)', async () => {
    await openWith()
    service.preview.mockRejectedValue(new ApiError(422, 'IMPORT_FILE_UNSUPPORTED', 'Envie um arquivo Excel (.xlsx) no modelo do RistoApp.'))
    await send()

    expect(text()).not.toContain('Conferência das fichas')
    expect(text()).toContain('2. Envie o arquivo preenchido')
    expect(wrapper.get('[role="alert"]').text()).toBe('Envie um arquivo Excel (.xlsx) no modelo do RistoApp.')
  })

  it('says why nothing can be registered (case 37)', async () => {
    await openWith(only([PESTO], [dishOf(8)]))
    expect(bar()).toBe('Corrija os erros no Excel e envie de novo.')
    expect(button('Cadastrar fichas').attributes('disabled')).toBeDefined()

    await openWith(only([SAUCE], []))
    await box(1).setValue(false)
    expect(bar()).toBe('Nenhuma ficha marcada.')
    expect(button('Cadastrar fichas').attributes('disabled')).toBeDefined()
    await box(1).setValue(true)
    expect(bar()).toBe('1 ficha marcada: 1 preparo')
    expect(hasButton('Cadastrar 1 ficha')).toBe(true)
  })

  it('says that everything is already registered, not that there are errors (finding 20)', async () => {
    await openWith(only([], [dishOf(11)]))
    expect(bar()).toBe('Todas as fichas deste arquivo já estão cadastradas.')
    expect(button('Cadastrar fichas').attributes('disabled')).toBeDefined()

    await openWith(only([], [dishOf(11), dishOf(9)])) // one still has an error
    expect(bar()).toBe('Corrija os erros no Excel e envie de novo.')
  })
})

describe('result', () => {
  it('shows the totals and what is left to complete (case 38)', async () => {
    await openWith()
    await tab('Pratos')
    await box(12).setValue(false)
    service.confirm.mockResolvedValue({ ...copy(RESULT), dishes_created: 4 })
    await save('Cadastrar 7 fichas')

    expect(text()).toContain('Importação concluída.')
    expect(text()).toContain('7 fichas cadastradas')
    expect(text()).toContain('3 preparos e 4 pratos já estão em Fichas Técnicas.')
    expect(document.activeElement?.textContent?.trim()).toMatch(/^7 fichas\s+cadastradas$/)
    const pending = clean(wrapper.get('[data-part="pending"]'))
    for (const expected of [
      'O que falta completar', 'As fichas já valem. Estes pontos deixam o estoque e o custo certos.',
      'Molho Bolonhesa está sem estoque mínimo e máximo', 'Sem os limites, o RistoApp não avisa quando o preparo está acabando.',
      'Pão italiano está sem custo', 'O custo de Bruschetta de Tomate fica incompleto até a primeira entrada com valor.',
      '3 fichas com erro ficaram de fora',
      'Pesto Genovês, Nhoque ao Pesto e Risoto de Funghi. Corrija a planilha e envie de novo: as já cadastradas são ignoradas.',
      '1 ficha desmarcada ficou de fora', 'Tiramisù. Envie o arquivo de novo para cadastrar.',
    ]) expect(pending).toContain(expected)
    expect(link('Definir limites').attributes('href')).toBe(`/estoque/insumos/${RESULT.pending_limits[0]!.item_id}`)
    expect(link('Abrir insumo').attributes('target')).toBe('_blank')
  })

  it('says which limit is missing and hides the card with nothing pending (case 38)', async () => {
    const limit = RESULT.pending_limits[0]!
    const some = Array.from({ length: 2 }, (_, index) => ({ ...limit, name: `Molho ${index}`, missing_max: index !== 0, missing_min: index !== 1 }))
    const cost = RESULT.pending_costs[0]!
    const costs = Array.from({ length: 12 }, (_, index) => ({ ...cost, name: `Pão ${index}` }))
    service.confirm.mockResolvedValue({ productions_created: 1, dishes_created: 0, pending_limits: some, pending_costs: costs })
    await openWith(only([SAUCE], []))
    await save('Cadastrar 1 ficha')

    expect(text()).toContain('1 ficha cadastrada')
    expect(text()).toContain('1 preparo já está em Fichas Técnicas.')
    expect(text()).toContain('Molho 0 está sem estoque mínimo')
    expect(text()).toContain('Molho 1 está sem estoque máximo')
    expect(text()).not.toContain('Pão 11')
    await button('Ver todos (12)').trigger('click')
    expect(text()).toContain('Pão 11')

    service.confirm.mockResolvedValue({ productions_created: 1, dishes_created: 0, pending_limits: [], pending_costs: [] })
    await openWith(only([SAUCE], []))
    await save('Cadastrar 1 ficha')
    expect(wrapper.find('[data-part="pending"]').exists()).toBe(false)
  })

  it('gathers three or more productions without limits in one line (finding 8)', async () => {
    const limit = RESULT.pending_limits[0]!
    const some = (missing: (index: number) => object) => Array.from({ length: 80 }, (_, index) => ({ ...limit, name: `Molho ${index}`, ...missing(index) }))
    const lines = () => wrapper.findAll('[data-part="pending"] li').map(clean)
    service.confirm.mockResolvedValue({ productions_created: 80, dishes_created: 0, pending_costs: [], pending_limits: some(() => ({})) })
    await openWith(only([SAUCE], []))
    await save('Cadastrar 1 ficha')

    expect(lines()).toHaveLength(1)
    expect(lines()[0]).toContain('80 preparos estão sem estoque mínimo e máximo')
    expect(lines()[0]).toContain('Sem os limites, o RistoApp não avisa quando o preparo está acabando.')
    expect(link('Definir limites').attributes()).toMatchObject({ href: '/estoque?nivel=pending_limits', target: '_blank' })

    service.confirm.mockResolvedValue({
      productions_created: 3, dishes_created: 0, pending_costs: [],
      pending_limits: some((index) => ({ missing_max: index !== 0 })).slice(0, 3),
    })
    await openWith(only([SAUCE], []))
    await save('Cadastrar 1 ficha')
    expect(lines()[0]).toContain('3 preparos estão sem estoque mínimo ou máximo')
  })

  it('starts another import, with the recipes and the stock reloaded (case 39)', async () => {
    await open()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
    await send()
    await save()

    expect(invalidate.mock.calls.map(([filters]) => (filters as { queryKey: unknown }).queryKey)).toEqual([recipeKeys.all, ['inventory']])
    await button('Importar outro arquivo').trigger('click')
    expect(text()).toContain('1. Baixe e preencha o modelo')
    expect(text()).toContain('Arraste o arquivo aqui ou escolha no computador')
    expect(text()).not.toContain('Conferência das fichas')
  })
})

describe('focus and position (verification of the import)', () => {
  /** Rectangle of the elements that match, in a window of 768 px; the others stay at zero. */
  function place(rects: Record<string, { top: number; bottom: number }>): ReturnType<typeof vi.fn> {
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
      const found = Object.entries(rects).find(([selector]) => this.matches(selector))
      return { top: 100, bottom: 140, ...found?.[1] } as DOMRect
    })
    const scrollIntoView = vi.fn()
    Element.prototype.scrollIntoView = scrollIntoView
    return scrollIntoView
  }
  afterEach(() => vi.restoreAllMocks())

  it('shows a failure that is behind the bar and gives it the focus (finding 1)', async () => {
    const scrollIntoView = place({ '[data-part="confirm-failure"]': { top: 640, bottom: 760 }, '[data-part="import-dock"]': { top: 690, bottom: 752 } })
    service.confirm.mockRejectedValueOnce(new ApiError(409, 'IMPORT_CHANGED', 'mudou'))
    await openWith()
    await save()

    const alert = wrapper.get('[data-part="confirm-failure"]').element
    expect(document.activeElement).toBe(alert)
    expect(scrollIntoView.mock.contexts).toEqual([alert])
  })

  it('does not move the page when the failure is above the bar (finding 1)', async () => {
    const scrollIntoView = place({ '[data-part="confirm-failure"]': { top: 500, bottom: 620 }, '[data-part="import-dock"]': { top: 690, bottom: 752 } })
    service.confirm.mockRejectedValueOnce(new ApiError(409, 'IMPORT_CHANGED', 'mudou'))
    await openWith()
    await save()

    expect(document.activeElement).toBe(wrapper.get('[data-part="confirm-failure"]').element)
    expect(scrollIntoView).not.toHaveBeenCalled()
  })

  const press = async (label: string) => {
    button(label).element.focus()
    await button(label).trigger('click')
    await flushPromises()
  }

  it('goes back to the production when it is marked again (finding 2)', async () => {
    await openWith()
    await box(3).setValue(false)
    await press('Marcar de novo')
    expect(document.activeElement).toBe(box(3).element)

    // The row is in the other tab: the title of the review instead
    await box(3).setValue(false)
    await tab('Pratos')
    await press('Marcar de novo')
    expect(document.activeElement?.id).toBe('import-review-title')
  })

  it('goes to the review when the notice checked again is gone (finding 2)', async () => {
    await openWith()
    service.preview.mockResolvedValue({ ...copy(PREVIEW), missing_items: [] })
    await press('Conferir de novo')
    expect(document.activeElement?.id).toBe('import-review-title')

    service.confirm.mockRejectedValueOnce(new ApiError(409, 'IMPORT_CHANGED', 'mudou'))
    await save()
    await press('Conferir de novo')
    expect(document.activeElement?.id).toBe('import-review-title')
  })

  it('keeps the focus on "Conferir de novo" while items are still missing (finding 2)', async () => {
    await openWith()
    await press('Conferir de novo')
    expect(document.activeElement).toBe(button('Conferir de novo').element)
  })

  it('keeps a place for the focus when the other buttons leave (finding 19)', async () => {
    await open()
    service.preview.mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão.'))
    button('Escolher arquivo').element.focus()
    await send()
    expect(document.activeElement?.id).toBe('import-file-title')

    await press('Tentar de novo')
    expect(document.activeElement?.id).toBe('import-review-title')

    await save()
    await press('Importar outro arquivo')
    expect(document.activeElement?.id).toBe('import-title')
  })

  it('goes to the first line that "Ver todos" brings (finding 19)', async () => {
    const missing_items = Array.from({ length: 12 }, (_, index) => ({ name: `Insumo ${index}`, lines: [5 + index], recipes: ['Lasanha'] }))
    const unassigned = missing_items.map((item, index) => ({ sheet: 'Insumos', lines: [40 + index], field: 'Ficha', message: `${item.name} sem ficha.` }))
    const pending_costs = missing_items.map((item, index) => ({ item_id: `cost-${index}`, name: item.name, recipes: ['Lasanha'] }))
    service.confirm.mockResolvedValue({ ...copy(RESULT), pending_costs } as RecipeImportResult)
    await openWith({ ...copy(PREVIEW), missing_items, unassigned } as RecipeImportPreview)

    // The body has every text: only a line counts
    const focusedLine = () => (document.activeElement?.matches('li') ? document.activeElement.textContent : '')
    await press('Ver todos (12)')
    expect(focusedLine()).toContain('Insumo 10')
    await press('Ver todas (12)')
    expect(focusedLine()).toContain('Insumo 10 sem ficha.')
    await save()
    await press('Ver todos (12)')
    expect(focusedLine()).toContain('Insumo 10 está sem custo')
  })

  it('shows what went along beside the bar, not above the table (finding 13)', async () => {
    await openWith()
    await box(3).setValue(false)

    const dock = wrapper.get('[data-part="import-dock"]')
    expect(dock.classes()).toEqual(expect.arrayContaining(['sticky', 'bottom-4']))
    expect([...dock.element.children].map((part) => (part as HTMLElement).dataset.part)).toEqual(['dragged', 'import-bar'])
    expect(dock.get('[data-part="import-bar"]').classes()).not.toContain('sticky')
  })

  it('shows the status after the name while the table scrolls sideways (finding 7)', async () => {
    const headers = () => wrapper.findAll('thead th').map(clean)
    vi.stubGlobal('matchMedia', (query: string) => ({
      matches: query.includes('min-width: 1280px'), media: query, addEventListener: () => {}, removeEventListener: () => {},
    }))
    await openWith()
    expect(headers()).toEqual(['Marcar', 'Preparo', 'Rende', 'Insumos', 'Conservação', 'Situação', 'Detalhes'])

    vi.stubGlobal('matchMedia', (query: string) => ({ matches: false, media: query, addEventListener: () => {}, removeEventListener: () => {} }))
    await openWith()
    expect(headers()).toEqual(['Marcar', 'Preparo', 'Situação', 'Detalhes', 'Rende', 'Insumos', 'Conservação'])
    await tab('Pratos')
    expect(headers().slice(0, 4)).toEqual(['Marcar', 'Prato', 'Situação', 'Detalhes'])
  })

  it('highlights why the page did not change each time leaving is refused (finding 16)', async () => {
    service.confirm.mockReturnValue(new Promise(() => {}))
    await openWith()
    await save()
    const highlight = () => wrapper.find('[data-part="leave-blocked"]')
    expect(highlight().exists()).toBe(false)

    drawerOpen.value = true // chosen in the menu of a phone, which covers the bar
    await router.push('/fichas-tecnicas')
    await flushPromises()
    expect(drawerOpen.value).toBe(false)
    expect(clean(highlight())).toBe('Não feche esta página.')
    const first = highlight().element
    // A new element: read again by a screen reader, and drawn again
    await router.push('/fichas-tecnicas')
    await flushPromises()
    expect(clean(highlight())).toBe('Não feche esta página.')
    expect(highlight().element).not.toBe(first)
  })

  it('puts the cards two by two on a phone, without cutting their texts (finding 11)', async () => {
    await openWith()
    expect(wrapper.get('[aria-label="Situação das fichas do arquivo"]').classes()).toContain('grid-cols-2')
    for (const card of wrapper.findAllComponents({ name: 'BaseStatCard' })) expect(card.props('compact')).toBe(true)
  })
})

describe('leaving the review (finding 10)', () => {
  const leaving = () => document.querySelector('[role="alertdialog"]')
  const reload = () => {
    const event = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(event)
    return event.defaultPrevented
  }

  it('does not ask when nothing was unmarked', async () => {
    await openWith()
    expect(reload()).toBe(false)
    await button('Cancelar').trigger('click')
    await flushPromises()
    expect(leaving()).toBeNull()
    expect(router.currentRoute.value.name).toBe(RECIPES_OVERVIEW_ROUTE_NAME)
  })

  it('asks before losing what was unmarked, and stays or leaves', async () => {
    await openWith()
    await tab('Pratos')
    await box(12).setValue(false)
    expect(reload()).toBe(true)

    await button('Cancelar').trigger('click')
    await flushPromises()
    expect(clean(dialog())).toContain('Sair da conferência?')
    expect(clean(dialog())).toContain('O que você desmarcou não fica guardado. Para voltar a conferir, envie o arquivo de novo.')
    await dialogButton('Continuar conferindo').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(RECIPE_IMPORT_ROUTE_NAME)
    expect(box(12).element.checked).toBe(false)

    await button('Voltar para Fichas Técnicas').trigger('click')
    await flushPromises()
    await dialogButton('Sair').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(RECIPES_OVERVIEW_ROUTE_NAME)
  })

  it('closes the menu of a phone behind the question, and gives the focus a place', async () => {
    await openWith()
    await box(1).setValue(false)
    drawerOpen.value = true
    await router.push('/fichas-tecnicas')
    await flushPromises()
    expect(drawerOpen.value).toBe(false)
    await dialogButton('Continuar conferindo').trigger('click')
    await flushPromises()
    expect(document.activeElement?.id).toBe('import-review-title')
  })

  it('does not hold who lost the session, nor who finished the import', async () => {
    await openWith()
    await box(1).setValue(false)
    await save('Cadastrar 3 fichas')
    expect(reload()).toBe(false)

    await openWith()
    await box(1).setValue(false)
    useAuthStore().clearSession()
    await router.push('/fichas-tecnicas')
    expect(router.currentRoute.value.name).toBe(RECIPES_OVERVIEW_ROUTE_NAME)
  })
})

describe('names (ADR-005)', () => {
  it('speaks of preparos and insumos in every part of the screen', async () => {
    const old = /produç|ingrediente|cardápio|receita/i
    await open()
    expect(text()).not.toMatch(old)
    await send()
    for (const label of ['Preparos', 'Pratos']) {
      await tab(label)
      for (const node of wrapper.findAll('[data-open][aria-expanded="false"]')) await node.trigger('click')
      expect(text()).not.toMatch(old)
      for (const status of ['ready', 'warning', 'error', 'existing']) {
        await filter(status)
        expect(text()).not.toMatch(old)
      }
      await filter(null)
    }
    await button('Cadastrar 8 fichas').trigger('click')
    await flushPromises()
    expect(dialog().text()).not.toMatch(old)
    await dialogButton('Cadastrar 8 fichas').trigger('click')
    await flushPromises()
    expect(text()).toContain('8 fichas cadastradas')
    expect(text()).not.toMatch(old)
  })

  it('agrees with the noun in both tabs', async () => {
    await openWith(only([SAUCE, BOLOGNESE], []))
    await filter('existing')
    expect(text()).toContain('Nenhum preparo já cadastrado.')
    await tab('Pratos')
    await filter(null)
    expect(text()).toContain('Nenhum prato no arquivo.')
  })
})

describe('on a phone', () => {
  it('shows one card per recipe, with the box, the status and the detail (case 40)', async () => {
    vi.stubGlobal('matchMedia', (query: string) => ({
      matches: query.includes('max-width: 639px'), media: query, addEventListener: () => {}, removeEventListener: () => {},
    }))
    await openWith()

    expect(wrapper.find('table').exists()).toBe(false)
    const card = row(1)
    expect(card.element.tagName).toBe('LI')
    expect(clean(card)).toContain('Molho de Tomate RústicoBases, Molhos & Caldos')
    expect(clean(card)).toMatch(/Rende ?8 kg ?· 40 porções ?Insumos ?6 insumos ?Conservação ?Refrigerado, 3 dias ?Congelado, 90 dias/)
    expect(clean(card)).toMatch(/Com aviso ?Ver detalhes$/)
    expect(box(1).element.checked).toBe(true)
    const open = card.get('[data-open="1"]')
    expect([open.text(), open.attributes('aria-expanded')]).toEqual(['Ver detalhes', 'false'])
    await open.trigger('click')
    expect(card.get('[data-open="1"]').attributes('aria-expanded')).toBe('true')
    expect(clean(card.get('[data-part="card-detail"]'))).toMatch(/Tomate pelado ?Bruta ?9,000 kg ?Líquida ?9,000 kg ?Fator ?1,00/)

    await tab('Pratos')
    expect(clean(row(5))).toMatch(/Preço de venda ?R\$ 62,00/)
  })
})
