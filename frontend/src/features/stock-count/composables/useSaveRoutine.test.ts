import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { ALL_ITEMS_ROUTINE, GROUP_OPTIONS, MARCOS, routineDetail } from '../test-support/fixtures'
import { routineFormSchema } from '../schemas/routine-form.schema'
import { stockCountService } from '../service'
import { testRouter } from '../test-support/test-utils'
import { fromRoutine } from './useRoutineForm'
import { useSaveRoutine } from './useSaveRoutine'

const ROUTINE = routineDetail()
const values = (overrides: Record<string, unknown> = {}) => routineFormSchema.parse({ ...fromRoutine(ROUTINE, GROUP_OPTIONS), ...overrides })

async function setup() {
  const router = testRouter()
  await router.push('/contagem/rotinas/nova')
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useSaveRoutine>
  mount(
    defineComponent({
      setup() {
        api = useSaveRoutine()
        return () => h('div')
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } },
  )
  return { router, api, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useSaveRoutine', () => {
  it('creates the routine and opens its detail with the notice', async () => {
    // Stock-Count 09 · case 12
    const create = vi.spyOn(stockCountService, 'createRoutine').mockResolvedValue(ROUTINE)
    const { router, api, invalidate } = await setup()

    expect(await api.save(values(), null)).toBe(true)
    await flushPromises()

    expect(create).toHaveBeenCalledWith({
      name: ROUTINE.name,
      instructions: ROUTINE.instructions,
      default_responsible_id: MARCOS.id,
      modality: 'blind',
      frequency: 'weekly',
      weekdays: [2],
      month_day: null,
      scheduled_time: '08:30',
      all_items: false,
      group_ids: ROUTINE.groups.map((group) => group.id),
    })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
    expect(router.currentRoute.value.fullPath).toBe(`/contagem/rotinas/${ROUTINE.id}`)
    expect(router.options.history.state.notice).toEqual({ text: 'Rotina criada.', tone: 'success' })
  })

  it('sends only the name when only the name changed', async () => {
    // Stock-Count 09 · case 13
    const update = vi.spyOn(stockCountService, 'updateRoutine').mockResolvedValue(routineDetail({ name: 'Bebidas' }))
    const { router, api } = await setup()

    expect(await api.save(values({ name: 'Bebidas' }), ROUTINE)).toBe(true)
    await flushPromises()

    expect(update).toHaveBeenCalledWith(ROUTINE.id, { name: 'Bebidas' })
    expect(router.options.history.state.notice).toEqual({ text: 'Rotina atualizada.', tone: 'success' })
  })

  it('puts each error of the API where it belongs and keeps the form', async () => {
    // Stock-Count 09 · case 14
    const create = vi.spyOn(stockCountService, 'createRoutine')
    const { router, api } = await setup()
    const fail = async (error: Error) => {
      create.mockRejectedValueOnce(error)
      expect(await api.save(values(), null)).toBe(false)
    }

    await fail(new ApiError(409, 'ROUTINE_NAME_TAKEN', 'x'))
    expect(api.errors.value.name).toBe('Já existe uma rotina com este nome. Escolha outro nome.')
    await fail(new ApiError(422, 'ROUTINE_RESPONSIBLE_INVALID', 'x'))
    expect(api.errors.value).toEqual({ defaultResponsibleId: 'Escolha um responsável ativo (administrador ou estoquista).' })
    await fail(new ApiError(422, 'ROUTINE_NO_ACTIVE_GROUPS', 'x'))
    expect(api.errors.value.groups).toBe('Escolha ao menos 1 grupo, ou conte todos os insumos.')
    await fail(new ApiError(422, 'VALIDATION_ERROR', 'x', {}, [{ field: 'group_ids', message: 'Send the groups, or all_items without groups.' }]))
    expect(api.errors.value).toEqual({ groups: 'Escolha ao menos 1 grupo, ou conte todos os insumos.' })
    await fail(new ApiError(422, 'ROUTINE_GROUP_INVALID', 'x'))
    expect(api.errors.value.groups).toBe('Algum grupo escolhido não existe ou está inativo.')
    await fail(new ApiError(409, 'ROUTINE_MODALITY_LOCKED', 'x'))
    expect(api.errors.value.modality).toBe('Esta rotina já iniciou contagens. A modalidade não muda depois disso.')
    expect(api.modalityLocked.value).toBe(true)
    await fail(new Error('Network Error'))
    expect(api.saveFailed.value).toBe(true)
    expect(router.currentRoute.value.name).toBe('contagem-rotina-nova')
  })

  // --- "Todos os insumos" (Stock-Count 26) ---------------------------------------------------------

  it('switches a routine of groups to all items: all_items only, and the informative notice', async () => {
    // Stock-Count 26 · cases 06 and 07
    const update = vi.spyOn(stockCountService, 'updateRoutine').mockResolvedValue(ALL_ITEMS_ROUTINE)
    const { router, api } = await setup()

    expect(await api.save(values({ allItems: true }), ROUTINE)).toBe(true)
    await flushPromises()

    expect(update).toHaveBeenCalledWith(ROUTINE.id, { all_items: true })
    expect(router.options.history.state.notice).toEqual({
      text: 'Rotina salva. Ela conta todos os insumos a partir da próxima contagem.',
      tone: 'info',
    })
  })

  it('back to groups sends all_items false with the groups', async () => {
    // Stock-Count 26 §6.1
    const update = vi.spyOn(stockCountService, 'updateRoutine').mockResolvedValue(ROUTINE)
    const { api } = await setup()
    const groups = fromRoutine(ROUTINE, GROUP_OPTIONS).groups

    expect(await api.save(routineFormSchema.parse({ ...fromRoutine(ALL_ITEMS_ROUTINE, GROUP_OPTIONS), groups, allItems: false }), ALL_ITEMS_ROUTINE)).toBe(true)

    expect(update).toHaveBeenCalledWith(ALL_ITEMS_ROUTINE.id, { all_items: false, group_ids: groups.map((group) => group.id) })
  })
})
