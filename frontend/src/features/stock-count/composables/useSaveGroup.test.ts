import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { GROUP_ITEMS, ROUTINES, group } from '../test-support/fixtures'
import { groupFormSchema } from '../schemas/group-form.schema'
import { stockCountService } from '../service'
import { testRouter } from '../test-support/test-utils'
import { useSaveGroup } from './useSaveGroup'

const formItems = GROUP_ITEMS.map((item) => ({ id: item.item_id, name: item.name, category: item.category, unit: item.unit, isActive: true }))
const values = (overrides: Record<string, unknown> = {}) =>
  groupFormSchema.parse({ name: 'Bebidas do Salão', description: 'Garrafas e latas da geladeira do salão', items: formItems, ...overrides })

async function setup(path = '/contagem/grupos/novo') {
  const router = testRouter()
  await router.push(path)
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useSaveGroup>
  mount(
    defineComponent({
      setup() {
        api = useSaveGroup()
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

describe('useSaveGroup', () => {
  it('creates the group with the items in order and goes to the list with the notice', async () => {
    // Stock-Count 08 · case 21
    const create = vi.spyOn(stockCountService, 'createGroup').mockResolvedValue(group())
    const { router, api, invalidate } = await setup()

    expect(await api.save(values({ items: [formItems[2], formItems[0]] }), null)).toBe(true)
    await flushPromises()

    expect(create).toHaveBeenCalledWith({
      name: 'Bebidas do Salão',
      description: 'Garrafas e latas da geladeira do salão',
      item_ids: [formItems[2]!.id, formItems[0]!.id],
    })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
    expect(router.currentRoute.value.name).toBe('contagem-grupos')
    expect(router.options.history.state.notice).toBe('Grupo criado.')
  })

  it('sends only the name when only the name changed', async () => {
    // Stock-Count 08 · case 22
    const update = vi.spyOn(stockCountService, 'updateGroup').mockResolvedValue(group({ name: 'Bebidas do Bar' }))
    const { router, api } = await setup(`/contagem/grupos/${group().id}`)

    expect(await api.save(values({ name: 'Bebidas do Bar' }), group())).toBe(true)
    await flushPromises()

    expect(update).toHaveBeenCalledWith(group().id, { name: 'Bebidas do Bar' })
    expect(router.options.history.state.notice).toBe('Grupo atualizado.')
  })

  it('translates each error of the API and keeps the form', async () => {
    // Stock-Count 08 · case 23
    const create = vi.spyOn(stockCountService, 'createGroup')
    const { router, api } = await setup()

    create.mockRejectedValueOnce(new ApiError(409, 'GROUP_NAME_TAKEN', 'Já existe um grupo com este nome. Escolha outro nome.', { name: 'Já existe um grupo com este nome. Escolha outro nome.' }))
    expect(await api.save(values(), null)).toBe(false)
    expect(api.nameError.value).toBe('Já existe um grupo com este nome. Escolha outro nome.')

    create.mockRejectedValueOnce(new ApiError(422, 'GROUP_ITEM_INACTIVE', 'Insumo inativo: remova Água Mineral 500 ml para salvar.'))
    expect(await api.save(values(), null)).toBe(false)
    expect(api.nameError.value).toBeNull()
    expect(api.inactiveItemName.value).toBe('Água Mineral 500 ml')

    create.mockRejectedValueOnce(new ApiError(422, 'GROUP_LIMIT_REACHED', 'x'))
    expect(await api.save(values(), null)).toBe(false)
    expect(api.alert.value).toBe('Você chegou ao limite de 200 grupos. Inative ou reaproveite um existente.')

    create.mockRejectedValueOnce(new ApiError(422, 'GROUP_ITEM_NOT_FOUND', 'x'))
    expect(await api.save(values(), null)).toBe(false)
    expect(api.alert.value).toBe('Algum insumo mudou ou saiu do estoque. Revise a lista.')
    expect(api.reloadItems.value).toBe(1)

    create.mockRejectedValueOnce(new Error('Network Error'))
    expect(await api.save(values(), null)).toBe(false)
    expect(api.saveFailed.value).toBe(true)
    expect(api.alert.value).toBeNull()
    expect(router.currentRoute.value.name).toBe('contagem-grupo-novo')
  })

  it('goes back to the routine form of ?retorno= with the new group, and ignores an unknown one', async () => {
    // Stock-Count 08 · case 24
    vi.spyOn(stockCountService, 'createGroup').mockResolvedValue(group())
    let { router, api } = await setup('/contagem/grupos/novo?retorno=contagem-rotina-nova')
    await api.save(values(), null)
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-rotina-nova')
    expect(router.options.history.state.createdGroupId).toBe(group().id)

    ;({ router, api } = await setup(`/contagem/grupos/novo?retorno=contagem-rotina-editar&rotina=${ROUTINES[0]!.id}`))
    await api.save(values(), null)
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe(`/contagem/rotinas/${ROUTINES[0]!.id}/editar`)

    ;({ router, api } = await setup('/contagem/grupos/novo?retorno=https://example.com'))
    await api.save(values(), null)
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-grupos')
  })
})
