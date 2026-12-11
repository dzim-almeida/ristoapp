import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, ROUTINE_ROUTE_NAME } from '../constants'
import { execution, executionDetail, MARCOS, page, RESPONSIBLES, routineDetail } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { LATER_ROUTES, signIn } from '../test-support/test-utils'
import type { Routine } from '../types'
import RoutineDetailView from './RoutineDetailView.vue'

const ROUTINE = routineDetail()
const OPEN = execution()
const STARTED = executionDetail({ id: 'f9a0b1c2-d3e4-4f5a-8b6c-7d8e9fa0b1c2', code: 'CT-0032' })
let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(stockCountService, 'listExecutions').mockResolvedValue(page([OPEN]))
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
  vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(executionDetail())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountDetail(routine: Routine | Error, role: Role = 'admin') {
  signIn(role)
  if (routine instanceof Error) vi.spyOn(stockCountService, 'getRoutine').mockRejectedValue(routine)
  else vi.spyOn(stockCountService, 'getRoutine').mockResolvedValue(routine)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/rotinas/:routineId', name: ROUTINE_ROUTE_NAME, component: RoutineDetailView },
      ...LATER_ROUTES.filter((record) => record.name !== ROUTINE_ROUTE_NAME),
    ],
  })
  await router.push(`/contagem/rotinas/${ROUTINE.id}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)
async function menuItems(): Promise<HTMLElement[]> {
  await wrapper!.get('[data-part="routine-menu"]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  return [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
}

describe('RoutineDetailView', () => {
  it('continues the open execution', async () => {
    // Stock-Count 09 · case 22
    await mountDetail(routineDetail({ open_execution: { id: OPEN.id, code: OPEN.code, status: 'in_progress' }, can_start: false }))

    expect(wrapper!.get('h1').text()).toBe(ROUTINE.name)
    expect(wrapper!.get('[data-part="routine-status"]').text()).toBe('Ativa')
    expect(button('Iniciar')).toBeUndefined()
    await button('Continuar contagem')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
    expect(router.currentRoute.value.params.executionId).toBe(OPEN.id)
  })

  it('starts the startable date and opens the progress; no button without can_start', async () => {
    // Stock-Count 09 · case 23
    const start = vi.spyOn(stockCountService, 'startOccurrence').mockResolvedValue(STARTED)
    await mountDetail(ROUTINE)

    await button('Iniciar')!.trigger('click')
    await flushPromises()
    expect(start).toHaveBeenCalledWith(ROUTINE.id, ROUTINE.startable_date, undefined)
    expect(router.currentRoute.value.params.executionId).toBe(STARTED.id)

    wrapper!.unmount()
    await mountDetail(routineDetail({ can_start: false }))
    expect(button('Iniciar')).toBeUndefined()
    expect(button('Continuar contagem')).toBeUndefined()
  })

  it('asks who counts when the default responsible was disabled', async () => {
    // Stock-Count 09 · case 24
    const start = vi
      .spyOn(stockCountService, 'startOccurrence')
      .mockRejectedValueOnce(new ApiError(422, 'RESPONSIBLE_INVALID', 'x'))
      .mockResolvedValueOnce(STARTED)
    await mountDetail(ROUTINE)

    await button('Iniciar')!.trigger('click')
    await flushPromises()
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog.textContent).toContain('Quem conta?')
    wrapper!.findAllComponents(BaseSelect).at(-1)!.vm.$emit('update:modelValue', MARCOS.id)
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Iniciar')!.click()
    await flushPromises()

    expect(start).toHaveBeenLastCalledWith(ROUTINE.id, ROUTINE.startable_date, MARCOS.id)
    expect(router.currentRoute.value.params.executionId).toBe(STARTED.id)
  })

  it('shows the blocking execution and reloads the routine', async () => {
    // Stock-Count 09 · case 25
    vi.spyOn(stockCountService, 'startOccurrence').mockRejectedValue(
      new ApiError(409, 'OCCURRENCE_BLOCKED_BY_OPEN', 'Conclua ou cancele a contagem CT-0030 antes de iniciar outra desta rotina.'),
    )
    await mountDetail(ROUTINE)
    const reads = vi.mocked(stockCountService.getRoutine).mock.calls.length

    await button('Iniciar')!.trigger('click')
    await flushPromises()
    expect(wrapper!.text()).toContain('Conclua ou cancele a contagem CT-0030 antes de iniciar outra desta rotina.')
    expect(vi.mocked(stockCountService.getRoutine).mock.calls.length).toBeGreaterThan(reads)
  })

  it('shows a paused routine', async () => {
    // Stock-Count 09 · case 26
    const resume = vi.spyOn(stockCountService, 'setRoutineStatus').mockResolvedValue(ROUTINE)
    await mountDetail(routineDetail({ status: 'paused', can_start: false, startable_date: null }))

    expect(wrapper!.get('[data-part="routine-status"]').text()).toBe('Pausada')
    expect(wrapper!.get('[data-part="paused-notice"]').text()).toBe(
      'Rotina pausada. Nenhuma nova ocorrência será gerada; as já gravadas permanecem.',
    )
    expect(button('Iniciar')).toBeUndefined()
    expect(wrapper!.findAll('tbody tr')).toHaveLength(1)
    const items = await menuItems()
    expect(items.map((item) => item.textContent?.trim())).toEqual(['Retomar rotina'])
    items[0]!.click()
    await flushPromises()
    expect(resume).toHaveBeenCalledWith(ROUTINE.id, 'active')
    expect(wrapper!.text()).toContain('Rotina retomada.')
  })

  it('cancels the startable day from the menu', async () => {
    const cancel = vi.spyOn(stockCountService, 'cancelDay').mockResolvedValue(executionDetail({ day_cancelled: true }))
    await mountDetail(ROUTINE)

    const items = await menuItems()
    expect(items.map((item) => item.textContent?.trim())).toEqual(['Pausar rotina', 'Cancelar o dia'])
    items[1]!.click()
    await flushPromises()
    const reason = document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Feriado municipal'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Cancelar o dia')!.click()
    await flushPromises()

    expect(cancel).toHaveBeenCalledWith(ROUTINE.id, ROUTINE.startable_date, 'Feriado municipal')
    expect(wrapper!.text()).toContain('Dia cancelado.')
  })

  it('shows the empty history, the error and the 404', async () => {
    // Stock-Count 09 · case 27
    vi.mocked(stockCountService.listExecutions).mockResolvedValue(page([]))
    await mountDetail(ROUTINE)
    expect(wrapper!.text()).toContain('Nenhuma contagem ainda')
    expect(wrapper!.text()).toContain('As contagens desta rotina aparecem aqui assim que a primeira for iniciada.')
    wrapper!.unmount()

    await mountDetail(new Error('Network Error'))
    expect(wrapper!.text()).toContain('Não foi possível carregar a rotina')
    expect(button('Tentar novamente')).toBeDefined()
    wrapper!.unmount()

    await mountDetail(new ApiError(404, 'ROUTINE_NOT_FOUND', 'x'))
    expect(wrapper!.text()).toContain('Rotina não encontrada')
  })

  it('lets the stockist start or continue only, without editing nor the menu', async () => {
    // Stock-Count 09 · case 28
    vi.mocked(stockCountService.getExecution).mockResolvedValue(executionDetail({ responsible: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza' } }))
    await mountDetail(routineDetail({ open_execution: { id: OPEN.id, code: OPEN.code, status: 'in_progress' } }), 'stockist')
    expect(button('Continuar contagem')).toBeDefined()
    expect(button('Editar rotina')).toBeUndefined()
    expect(wrapper!.find('[data-part="routine-menu"]').exists()).toBe(false)
    wrapper!.unmount()

    // Someone else's count: nothing to do
    vi.mocked(stockCountService.getExecution).mockResolvedValue(executionDetail())
    await mountDetail(routineDetail({ open_execution: { id: OPEN.id, code: OPEN.code, status: 'in_progress' }, can_start: false }), 'stockist')
    expect(button('Continuar contagem')).toBeUndefined()
    expect(button('Iniciar')).toBeUndefined()
  })
})
