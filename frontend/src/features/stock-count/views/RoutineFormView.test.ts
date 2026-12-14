import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { BaseChipGroup, BaseInput, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import CountKindCards from '../components/CountKindCards.vue'

import {
  GROUP_NEW_ROUTE_NAME,
  OVERVIEW_ROUTE_NAME,
  ROUTINE_EDIT_ROUTE_NAME,
  ROUTINE_NEW_ROUTE_NAME,
  ROUTINE_ROUTE_NAME,
} from '../constants'
import { ALL_ITEMS_PREVIEW, GROUP_OPTIONS, RESPONSIBLES, ROUTINE_PREVIEW, routineDetail } from '../test-support/fixtures'
import { requireAdmin } from '../route'
import { stockCountService } from '../service'
import { signIn } from '../test-support/test-utils'
import type { GroupOption } from '../types'
import RoutineFormView from './RoutineFormView.vue'

const ROUTINE = routineDetail()
const NEW_GROUP: GroupOption = { id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1', name: 'Carnes e Aves', description: 'Cortes', item_count: 10 }
let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  signIn('admin')
  vi.spyOn(stockCountService, 'listGroupOptions').mockResolvedValue(GROUP_OPTIONS)
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
  vi.spyOn(stockCountService, 'previewRoutine').mockResolvedValue(ROUTINE_PREVIEW)
  vi.spyOn(stockCountService, 'getRoutine').mockResolvedValue(ROUTINE)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountForm(path: string) {
  const empty = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: empty },
      { path: '/contagem/grupos/novo', name: GROUP_NEW_ROUTE_NAME, component: empty },
      { path: '/contagem/rotinas/nova', name: ROUTINE_NEW_ROUTE_NAME, component: RoutineFormView, beforeEnter: requireAdmin },
      { path: '/contagem/rotinas/:routineId', name: ROUTINE_ROUTE_NAME, component: empty },
      { path: '/contagem/rotinas/:routineId/editar', name: ROUTINE_EDIT_ROUTE_NAME, component: RoutineFormView, beforeEnter: requireAdmin },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
}

const nameInput = () => wrapper!.getComponent('[data-field="name"]').getComponent(BaseInput)
/** "O que contar" (Stock-Count 26, 37): a new routine opens in "Completa"; "Parcial" is the groups. */
async function chooseScope(scope: 'all' | 'groups') {
  wrapper!.getComponent(CountKindCards).vm.$emit('update:modelValue', scope === 'all' ? 'complete' : 'partial')
  await flushPromises()
}
const allItemsTotal = () => wrapper!.find('[data-part="all-items-total"]')
const groupNames = () => wrapper!.findAll('[data-part="routine-group"] p.font-medium').map((node) => node.text())

describe('RoutineFormView', () => {
  it('comes back from "Criar novo grupo" filled, with the new group chosen', async () => {
    // Stock-Count 09 · case 15
    await mountForm('/contagem/rotinas/nova')
    expect(wrapper!.get('h1').text()).toBe('Criar Rotina de Contagem')
    nameInput().vm.$emit('update:modelValue', 'Bebidas do Bar')
    await chooseScope('groups')

    wrapper!.findAll('button').find((button) => button.text() === 'Adicionar grupo')!.trigger('click')
    await flushPromises()
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Criar novo grupo')!.click()
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/contagem/grupos/novo?retorno=contagem-rotina-nova')

    // The group form saves and hands the id back (Stock-Count 08)
    vi.mocked(stockCountService.listGroupOptions).mockResolvedValue([...GROUP_OPTIONS, NEW_GROUP])
    await router.push({ name: ROUTINE_NEW_ROUTE_NAME, state: { createdGroupId: NEW_GROUP.id } })
    await flushPromises()

    expect((nameInput().find('input').element as HTMLInputElement).value).toBe('Bebidas do Bar')
    // The draft keeps the scope too (D4)
    expect(groupNames()).toEqual(['Carnes e Aves'])
  })

  it('shows the locked modality of a routine that already started a count', async () => {
    // Stock-Count 09 · case 16
    vi.mocked(stockCountService.getRoutine).mockResolvedValue(routineDetail({ modality_locked: true }))
    await mountForm(`/contagem/rotinas/${ROUTINE.id}/editar`)

    expect(wrapper!.get('h1').text()).toBe('Editar Rotina de Contagem')
    // Stock-Count 14 · case 14: both cards locked
    expect(wrapper!.findAll('[data-field="modality"] [role="radio"]').map((radio) => radio.attributes('aria-disabled'))).toEqual(['true', 'true'])
    expect(wrapper!.get('[data-part="modality-locked"]').text()).toBe(
      'Modalidade travada: esta rotina já iniciou contagens e a modalidade não muda depois disso.',
    )
    expect(wrapper!.get('[data-part="edit-notice"]').text()).toContain('As alterações valem a partir da próxima ocorrência.')
    expect(wrapper!.get('[data-part="last-change"]').text()).toBe('Última alteração por Carla Lima em 12/11/2026.')
    expect(groupNames()).toEqual(['Insumos Secos e Grãos', 'Bebidas do Salão'])
  })

  it.each(['/contagem/rotinas/nova', `/contagem/rotinas/${ROUTINE.id}/editar`])('takes the stockist from %s to the overview', async (path) => {
    // Stock-Count 09 · case 17
    signIn('stockist')
    await mountForm(path)

    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)
  })

  it('asks before leaving with changes, and not without', async () => {
    // Stock-Count 09 · case 18
    await mountForm(`/contagem/rotinas/${ROUTINE.id}/editar`)
    await router.push({ name: OVERVIEW_ROUTE_NAME })
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)

    await mountForm(`/contagem/rotinas/${ROUTINE.id}/editar`)
    nameInput().vm.$emit('update:modelValue', 'Outro nome')
    await flushPromises()
    await router.push({ name: OVERVIEW_ROUTE_NAME })
    await flushPromises()

    expect(router.currentRoute.value.name).toBe(ROUTINE_EDIT_ROUTE_NAME)
    expect(document.body.textContent).toContain('Descartar as alterações?')
  })

  it('saves the edit with only the name and keeps the form on a network failure', async () => {
    const update = vi.spyOn(stockCountService, 'updateRoutine').mockRejectedValueOnce(new Error('Network Error'))
    await mountForm(`/contagem/rotinas/${ROUTINE.id}/editar`)
    nameInput().vm.$emit('update:modelValue', 'Bebidas')
    await flushPromises()

    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(update).toHaveBeenCalledWith(ROUTINE.id, { name: 'Bebidas' })
    expect(wrapper!.text()).toContain('Erro ao salvar')
    expect(router.currentRoute.value.name).toBe(ROUTINE_EDIT_ROUTE_NAME)

    update.mockResolvedValueOnce(routineDetail({ name: 'Bebidas' }))
    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(ROUTINE_ROUTE_NAME)
  })

  it('shows the errors of an empty form after the submit, without calling the API', async () => {
    const create = vi.spyOn(stockCountService, 'createRoutine')
    await mountForm('/contagem/rotinas/nova')
    await chooseScope('groups')

    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(create).not.toHaveBeenCalled()
    expect(wrapper!.text()).toContain('Informe o nome da rotina.')
    expect(wrapper!.text()).toContain('Escolha ao menos um dia da semana.')
    expect(wrapper!.text()).toContain('Nenhum grupo escolhido')
    expect(wrapper!.text()).toContain('Escolha ao menos 1 grupo, ou conte todos os insumos.')
  })

  it('sends once the errors of a refused submit are fixed', async () => {
    const create = vi.spyOn(stockCountService, 'createRoutine').mockResolvedValue(ROUTINE)
    await mountForm('/contagem/rotinas/nova')
    await chooseScope('groups')
    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(create).not.toHaveBeenCalled()

    nameInput().vm.$emit('update:modelValue', 'Bebidas do Bar')
    wrapper!.getComponent(BaseChipGroup).vm.$emit('update:modelValue', ['2'])
    wrapper!.findAllComponents(BaseSelect)[0]!.vm.$emit('update:modelValue', RESPONSIBLES[0]!.id)
    wrapper!.findAll('button').find((button) => button.text() === 'Adicionar grupo')!.trigger('click')
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="dialog"] [data-part="group-option"] input')][0]!.click()
    await flushPromises()
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Adicionar 1 grupo')!.click()
    await flushPromises()
    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(create).toHaveBeenCalledWith(
      expect.objectContaining({ name: 'Bebidas do Bar', weekdays: [2], all_items: false, group_ids: [GROUP_OPTIONS[0]!.id] }),
    )
    expect(router.currentRoute.value.name).toBe(ROUTINE_ROUTE_NAME)
  })
})

describe('RoutineFormView · "Todos os insumos" (Stock-Count 26)', () => {
  async function fillNew() {
    nameInput().vm.$emit('update:modelValue', 'Contagem completa')
    wrapper!.getComponent(BaseChipGroup).vm.$emit('update:modelValue', ['2'])
    wrapper!.findAllComponents(BaseSelect)[0]!.vm.$emit('update:modelValue', RESPONSIBLES[0]!.id)
    // The preview waits 400 ms after the last change
    await new Promise((resolve) => setTimeout(resolve, 450))
    await flushPromises()
  }

  it('opens a new routine in all items with the total of today, and saves over 1,000', async () => {
    // Stock-Count 26 · case 05
    vi.mocked(stockCountService.previewRoutine).mockResolvedValue(ALL_ITEMS_PREVIEW)
    const create = vi.spyOn(stockCountService, 'createRoutine').mockResolvedValue(ROUTINE)
    await mountForm('/contagem/rotinas/nova')

    expect(wrapper!.getComponent(CountKindCards).props('modelValue')).toBe('complete')
    expect(wrapper!.find('[data-part="routine-groups"]').exists()).toBe(false)
    expect(allItemsTotal().text()).toContain('Preencha a frequência para ver quantos insumos entram hoje.')
    await fillNew()
    expect(stockCountService.previewRoutine).toHaveBeenLastCalledWith({ frequency: 'weekly', weekdays: [2], all_items: true })
    expect(allItemsTotal().text()).toContain('Entram só os grupos que contam no CMV')
    expect(allItemsTotal().text()).toContain('148 insumos hoje.')
    expect(allItemsTotal().find('a').attributes('href')).toBe('/estoque/grupos')
    expect(wrapper!.get('[data-part="all-items-caption"]').text()).toContain('um insumo novo de grupo do CMV entra sozinho')

    vi.mocked(stockCountService.previewRoutine).mockResolvedValue({ ...ALL_ITEMS_PREVIEW, unique_item_count: 1204, too_large: true })
    wrapper!.getComponent(BaseChipGroup).vm.$emit('update:modelValue', ['2', '4'])
    await new Promise((resolve) => setTimeout(resolve, 450))
    await flushPromises()
    expect(allItemsTotal().text()).toBe('Hoje são 1.204 insumos. Acima de 1.000 a contagem não inicia: use grupos, em mais de uma rotina.')

    // Over 1,000 only the start is refused (D3)
    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(create).toHaveBeenCalledWith(expect.objectContaining({ all_items: true }))
    expect(create.mock.calls[0]![0]).not.toHaveProperty('group_ids')
  })

  it('warns that the groups leave when an edit switches to all items, and keeps them to switch back', async () => {
    // Stock-Count 26 · case 06
    const update = vi.spyOn(stockCountService, 'updateRoutine').mockResolvedValue(routineDetail({ all_items: true, groups: [] }))
    await mountForm(`/contagem/rotinas/${ROUTINE.id}/editar`)
    expect(wrapper!.getComponent(CountKindCards).props('modelValue')).toBe('partial')
    expect(groupNames()).toHaveLength(2)

    await chooseScope('all')
    expect(wrapper!.get('[data-part="groups-leaving"]').text()).toBe('Os 2 grupos saem desta rotina')
    await chooseScope('groups')
    expect(groupNames()).toHaveLength(2)
    expect(wrapper!.find('[data-part="groups-leaving"]').exists()).toBe(false)

    await chooseScope('all')
    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(update).toHaveBeenCalledWith(ROUTINE.id, { all_items: true })
  })

  it('warns that no group counts in the CMV when the preview comes with 0, and still saves', async () => {
    // Stock-Count 37 · case 12 (Stock-Count 35 D4)
    vi.mocked(stockCountService.previewRoutine).mockResolvedValue({ ...ALL_ITEMS_PREVIEW, unique_item_count: 0 })
    const create = vi.spyOn(stockCountService, 'createRoutine').mockResolvedValue(routineDetail({ all_items: true, groups: [] }))
    await mountForm('/contagem/rotinas/nova')
    await fillNew()

    expect(allItemsTotal().text()).toContain('Nenhum grupo conta no CMV')
    expect(allItemsTotal().find('a').attributes('href')).toBe('/estoque/grupos')
    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(create).toHaveBeenCalledWith(expect.objectContaining({ all_items: true }))
  })

  it('shows the group section again with "Parcial"', async () => {
    // Stock-Count 37 · case 13
    await mountForm('/contagem/rotinas/nova')

    await chooseScope('groups')

    expect(wrapper!.find('[data-part="routine-groups"]').exists()).toBe(true)
    expect(wrapper!.find('[data-part="all-items-total"]').exists()).toBe(false)
  })

  it('goes to the detail with the informative notice after saving all items', async () => {
    // Stock-Count 26 · case 07
    vi.spyOn(stockCountService, 'createRoutine').mockResolvedValue(routineDetail({ all_items: true, groups: [] }))
    await mountForm('/contagem/rotinas/nova')
    await fillNew()

    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(ROUTINE_ROUTE_NAME)
    expect(router.options.history.state.notice).toEqual({
      text: 'Rotina salva. Ela conta todos os insumos a partir da próxima contagem.',
      tone: 'info',
    })
  })
})
