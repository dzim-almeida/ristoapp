import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { recipesService } from '../service'
import type { ConservationMode, ConservationModeOption, Paginated } from '../types'
import ConservationModesView from './ConservationModesView.vue'

function mode(index: number, overrides: Partial<ConservationMode> = {}): ConservationMode {
  return {
    id: `0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d4${index}`,
    name: `Modo ${index}`,
    temperature_range: 'até 4 °C',
    default_shelf_life: { value: 3, unit: 'days', hours: 72 },
    max_shelf_life: { value: 5, unit: 'days', hours: 120 },
    is_active: true,
    recipe_count: 0,
    created_at: '2026-11-05T12:00:00Z',
    updated_at: '2026-11-05T12:00:00Z',
    ...overrides,
  }
}

const REFRIGERADO = mode(1, { name: 'Refrigerado', recipe_count: 18 })
const CONGELADO = mode(2, {
  name: 'Congelado',
  temperature_range: '−18 °C ou menos',
  default_shelf_life: { value: 30, unit: 'days', hours: 720 },
  max_shelf_life: null,
  recipe_count: 6,
})
const QUENTE = mode(3, {
  name: 'Quente',
  temperature_range: 'acima de 60 °C',
  default_shelf_life: { value: 4, unit: 'hours', hours: 4 },
  max_shelf_life: { value: 6, unit: 'hours', hours: 6 },
  recipe_count: 2,
})

function page(items: ConservationMode[]): Paginated<ConservationMode> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: items.length, total_pages: 1 } }
}

const options = (items: ConservationMode[]): ConservationModeOption[] =>
  items.filter((item) => item.is_active).map(({ id, name, temperature_range, default_shelf_life, max_shelf_life }) => ({
    id,
    name,
    temperature_range,
    default_shelf_life,
    max_shelf_life,
  }))

let wrapper: VueWrapper | undefined

function stubList(items: ConservationMode[]) {
  const list = vi.spyOn(recipesService, 'listConservationModes').mockResolvedValue(page(items))
  const opts = vi.spyOn(recipesService, 'listConservationModeOptions').mockResolvedValue(options(items))
  return { list, opts }
}

async function mountView() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/fichas-tecnicas', name: 'fichas-tecnicas-visao-geral', component: { render: () => null } },
      { path: '/fichas-tecnicas/modos-conservacao', name: 'fichas-tecnicas-modos-conservacao', component: { render: () => null } },
    ],
  })
  await router.push('/fichas-tecnicas/modos-conservacao')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ConservationModesView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

const button = (text: string) => [...document.body.querySelectorAll('button')].find((candidate) => candidate.textContent?.trim() === text)
const click = async (text: string) => {
  const target = button(text)
  expect(target, `button "${text}"`).toBeDefined()
  target!.click()
  await flushPromises()
}
const dialog = () => document.body.querySelector<HTMLElement>('[role="dialog"], [role="alertdialog"]')

async function openMenu(name: string) {
  const trigger = document.body.querySelector<HTMLButtonElement>(`button[aria-label="Ações para ${name}"]`)
  expect(trigger, `menu of ${name}`).not.toBeNull()
  trigger!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
  await flushPromises()
}
async function choose(item: string) {
  const entry = [...document.body.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === item)
  expect(entry, `menu item ${item}`).toBeDefined()
  entry!.click()
  await flushPromises()
}

async function type(selector: string, value: string) {
  const input = document.body.querySelector<HTMLInputElement>(selector)
  expect(input, selector).not.toBeNull()
  input!.value = value
  input!.dispatchEvent(new Event('input', { bubbles: true }))
  input!.dispatchEvent(new Event('blur', { bubbles: true }))
  await flushPromises()
}

describe('ConservationModesView', () => {
  it('lists the modes with their range, periods, recipes and status, and counts the active ones', async () => {
    // case 2
    stubList([REFRIGERADO, CONGELADO, QUENTE, mode(4, { name: 'Sob vácuo', is_active: false })])
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Modos de conservação')
    const rows = wrapper!.findAll('tbody tr')
    expect(rows).toHaveLength(4)
    expect(rows[0]!.text()).toContain('Refrigerado')
    expect(rows[0]!.text()).toContain('até 4 °C')
    expect(rows[0]!.text()).toContain('3 dias')
    expect(rows[0]!.text()).toContain('5 dias')
    expect(rows[0]!.text()).toContain('18')
    expect(rows[1]!.text()).toContain('Sem teto')
    expect(rows[2]!.text()).toContain('4 horas')
    expect(rows[3]!.text()).toContain('Inativo')
    expect(wrapper!.get('[data-part="active-count"]').text()).toBe('3 de 10 modos ativos')
    expect(wrapper!.text()).toContain('Confirme os tetos com o responsável técnico do restaurante.')
  })

  it('sends the search and the status', async () => {
    // case 2
    const { list } = stubList([REFRIGERADO])
    await mountView()
    vi.useFakeTimers()

    await wrapper!.get('input[type="search"]').setValue('refri')
    await vi.advanceTimersByTimeAsync(300)
    vi.useRealTimers()
    await flushPromises()

    expect(list).toHaveBeenLastCalledWith({ search: 'refri', status: null, page: 1 })
  })

  it('offers the suggested modes on an empty list and shows the three after', async () => {
    // case 3
    const suggested = [REFRIGERADO, CONGELADO, QUENTE]
    const { list, opts } = stubList([])
    const suggest = vi
      .spyOn(recipesService, 'createSuggestedConservationModes')
      .mockResolvedValue({ created: suggested, skipped: [] })
    await mountView()

    expect(wrapper!.text()).toContain('Nenhum modo de conservação cadastrado.')
    list.mockResolvedValue(page(suggested))
    opts.mockResolvedValue(options(suggested))
    await click('Usar modos sugeridos')

    expect(suggest).toHaveBeenCalled()
    expect(wrapper!.text()).toContain('3 modos sugeridos foram criados.')
    for (const name of ['Refrigerado', 'Congelado', 'Quente']) expect(wrapper!.text()).toContain(name)
  })

  it('creates a mode and closes; a repeated name shows the error on the field', async () => {
    // case 4
    stubList([REFRIGERADO])
    const message = 'Já existe um modo de conservação com este nome.'
    const create = vi
      .spyOn(recipesService, 'createConservationMode')
      .mockRejectedValueOnce(new ApiError(409, 'CONSERVATION_MODE_ALREADY_EXISTS', message, { name: message }))
      .mockResolvedValueOnce(mode(5, { name: 'Sob vácuo refrigerado' }))
    await mountView()

    await click('Novo modo')
    expect(dialog()!.textContent).toContain('Novo modo de conservação')
    expect(dialog()!.textContent).toContain('As fichas podem usar um prazo diferente do padrão. O teto é opcional: com ele, o prazo de nenhuma ficha passa desse limite.')
    await type('input[name="name"]', 'Refrigerado')
    await type('input[name="temperatureRange"]', 'até 4 °C, embalado')
    await type('input[name="defaultValue"]', '5')
    await click('Salvar modo')

    expect(create).toHaveBeenCalledWith({
      name: 'Refrigerado',
      temperature_range: 'até 4 °C, embalado',
      default_shelf_life: { value: 5, unit: 'days' },
      max_shelf_life: null,
    })
    expect(dialog()!.textContent).toContain(message)

    await type('input[name="name"]', 'Sob vácuo refrigerado')
    await click('Salvar modo')
    expect(dialog()).toBeNull()
    expect(wrapper!.text()).toContain('Sob vácuo refrigerado foi criado.')
  })

  it('edits a mode taking the ceiling out', async () => {
    // case 5
    stubList([REFRIGERADO])
    const update = vi.spyOn(recipesService, 'updateConservationMode').mockResolvedValue({ ...REFRIGERADO, max_shelf_life: null })
    await mountView()

    await openMenu('Refrigerado')
    await choose('Editar')
    expect(dialog()!.textContent).toContain('Editar modo de conservação')
    expect(document.body.querySelector<HTMLInputElement>('input[name="maxValue"]')!.value).toBe('5')
    await type('input[name="maxValue"]', '')
    await click('Salvar modo')

    expect(update).toHaveBeenCalledWith(REFRIGERADO.id, {
      name: 'Refrigerado',
      temperature_range: 'até 4 °C',
      default_shelf_life: { value: 3, unit: 'days' },
      max_shelf_life: null,
    })
    expect(dialog()).toBeNull()
  })

  it('deactivates after confirming and reactivates at once', async () => {
    // case 6
    stubList([REFRIGERADO, mode(4, { name: 'Sob vácuo', is_active: false })])
    const status = vi.spyOn(recipesService, 'setConservationModeStatus').mockResolvedValue(REFRIGERADO)
    await mountView()

    await openMenu('Refrigerado')
    await choose('Inativar')
    expect(dialog()!.textContent).toContain('Inativar Refrigerado?')
    await click('Inativar')
    expect(status).toHaveBeenCalledWith(REFRIGERADO.id, false)
    expect(wrapper!.text()).toContain('Refrigerado foi inativado.')

    await openMenu('Sob vácuo')
    await choose('Reativar')
    expect(status).toHaveBeenLastCalledWith(mode(4).id, true)
  })

  it('shows the limit of active modes when reactivating one', async () => {
    // case 6
    stubList([mode(4, { name: 'Sob vácuo', is_active: false })])
    const message = 'A empresa já tem 10 modos de conservação ativos. Inative um antes de ativar outro.'
    vi.spyOn(recipesService, 'setConservationModeStatus').mockRejectedValue(
      new ApiError(409, 'CONSERVATION_MODE_LIMIT_REACHED', message),
    )
    await mountView()

    await openMenu('Sob vácuo')
    await choose('Reativar')
    expect(wrapper!.get('[role="alert"], [aria-live]').text()).toBeDefined()
    expect(wrapper!.text()).toContain(message)
  })

  it('offers to deactivate a mode in use instead of deleting it', async () => {
    // case 7
    stubList([REFRIGERADO])
    const remove = vi.spyOn(recipesService, 'deleteConservationMode')
    const status = vi.spyOn(recipesService, 'setConservationModeStatus').mockResolvedValue(REFRIGERADO)
    await mountView()

    await openMenu('Refrigerado')
    await choose('Excluir')
    expect(remove).not.toHaveBeenCalled()
    expect(dialog()!.textContent).toContain('Refrigerado tem 18 fichas')
    await click('Inativar')
    expect(status).toHaveBeenCalledWith(REFRIGERADO.id, false)
  })

  it('offers to deactivate when the API says the mode is in use by orders or lots', async () => {
    // case 7
    const unused = mode(5, { name: 'Sob vácuo' })
    stubList([unused])
    const message = 'Este modo é usado por fichas, ordens ou lotes. Inative-o em vez de excluir.'
    vi.spyOn(recipesService, 'deleteConservationMode').mockRejectedValue(new ApiError(409, 'CONSERVATION_MODE_IN_USE', message))
    await mountView()

    await openMenu('Sob vácuo')
    await choose('Excluir')
    await click('Excluir')
    expect(dialog()!.textContent).toContain(message)
    expect(button('Inativar')).toBeDefined()
  })

  it('lists the recipes above a lower ceiling', async () => {
    // case 8
    stubList([REFRIGERADO])
    const message = '2 fichas usam prazo acima deste teto. Ajuste-as antes.'
    vi.spyOn(recipesService, 'updateConservationMode').mockRejectedValue(
      new ApiError(409, 'SHELF_LIFE_CEILING_BELOW_RECIPES', message, { max_shelf_life: message }, [
        { field: 'max_shelf_life', message: 'Molho de Tomate Base: 5 dias' },
        { field: 'max_shelf_life', message: 'Fundo de Legumes: 4 dias' },
      ]),
    )
    await mountView()

    await openMenu('Refrigerado')
    await choose('Editar')
    await type('input[name="maxValue"]', '3')
    await click('Salvar modo')

    const text = dialog()!.textContent
    expect(text).toContain(message)
    expect(text).toContain('Molho de Tomate Base: 5 dias')
    expect(text).toContain('Fundo de Legumes: 4 dias')
  })
})
