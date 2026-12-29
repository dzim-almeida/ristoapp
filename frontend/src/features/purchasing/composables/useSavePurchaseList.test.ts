import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'

import {
  PURCHASE_LIST_DELETED_NOTICE,
  PURCHASE_LIST_GONE_NOTICE,
  PURCHASE_LIST_SAVED_NOTICE,
  PURCHASE_LIST_UPDATED_NOTICE,
  purchasingKeys,
} from '../constants'
import { LIST_ID, option, purchaseListDetail } from '../purchase.fixtures'
import { purchaseService } from '../service'
import type { PurchaseListDetail } from '../types'
import { usePurchaseListForm } from './usePurchaseListForm'
import { useSavePurchaseList } from './useSavePurchaseList'

let router: Router
const stub = { render: () => null }
const allowNextLeave = vi.fn()

async function setup(initial: PurchaseListDetail | null) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras/listas', name: 'compras-listas', component: stub },
      { path: '/compras/listas/nova', name: 'compras-listas-nova', component: stub },
      { path: '/compras/listas/:listId', name: 'compras-listas-lista', component: stub },
      { path: '/compras/listas/:listId/editar', name: 'compras-listas-editar', component: stub },
    ],
  })
  await router.push(initial ? `/compras/listas/${initial.id}/editar` : '/compras/listas/nova')
  const detail = ref(initial)
  let api!: ReturnType<typeof useSavePurchaseList>
  let form!: ReturnType<typeof usePurchaseListForm>
  const Host = defineComponent({
    setup() {
      form = usePurchaseListForm(detail)
      api = useSavePurchaseList({ listId: ref(initial?.id), allowNextLeave })
      return () => null
    },
  })
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  mount(Host, { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } })
  await flushPromises()
  const save = () => api.save(form.snapshot(), form.baseline.value, initial?.updated_at ?? null)
  return { api, form, client, save }
}

const apiError = (code: string, message = 'Falhou', fields: Record<string, string> = {}, status = 409) => new ApiError(status, code, message, fields)

beforeEach(() => {
  // Pin "today": the schema refuses a changed "Começa em" before today, so the dates below must stay in the future.
  // Only Date is faked: TanStack Query and flushPromises keep the real timers.
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-19T15:00:00Z'))
  allowNextLeave.mockReset()
  document.body.innerHTML = ''
})
afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useSavePurchaseList (Purchasing 16 §8.5)', () => {
  it('creates a valid new list, fills the cache of the detail and goes to it with the notice', async () => {
    // case 18
    const created = purchaseListDetail()
    const create = vi.spyOn(purchaseService, 'createPurchaseList').mockResolvedValue(created)
    const { form, client, save } = await setup(null)
    form.values.name = 'Hortifrúti da semana'
    form.values.weekdays = [1, 3]
    form.addItem(option())

    await save()

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ name: 'Hortifrúti da semana', frequency: 'weekly', weekdays: [1, 3] }))
    expect(client.getQueryData(purchasingKeys.purchaseList(LIST_ID))).toEqual(created)
    expect(allowNextLeave).toHaveBeenCalledOnce()
    expect(router.currentRoute.value.name).toBe('compras-listas-lista')
    expect((router.options.history.state as { notice?: string }).notice).toBe(PURCHASE_LIST_SAVED_NOTICE)
  })

  it('does not call the API for an invalid form and shows the issues by field', async () => {
    const create = vi.spyOn(purchaseService, 'createPurchaseList')
    const { api, save } = await setup(null)

    await save()

    expect(create).not.toHaveBeenCalled()
    expect(api.feedback.value?.fields).toMatchObject({ name: expect.any(String), weekdays: expect.any(String), items: 'Inclua ao menos um insumo.' })
  })

  it('edits with only what changed, the token, and goes to the detail with "Alterações salvas."', async () => {
    // case 19
    const update = vi.spyOn(purchaseService, 'updatePurchaseList').mockResolvedValue(purchaseListDetail({ name: 'Novo nome' }))
    const { form, save } = await setup(purchaseListDetail())
    form.values.name = 'Novo nome'

    await save()

    expect(update).toHaveBeenCalledWith(LIST_ID, { expected_updated_at: '2026-12-18T17:32:00.000Z', name: 'Novo nome' })
    expect(router.currentRoute.value.name).toBe('compras-listas-lista')
    expect((router.options.history.state as { notice?: string }).notice).toBe(PURCHASE_LIST_UPDATED_NOTICE)
  })

  it('puts PURCHASE_LIST_NAME_TAKEN on the name field and takes the focus there', async () => {
    // case 20
    const input = document.createElement('div')
    input.dataset.field = 'name'
    input.innerHTML = '<input />'
    document.body.append(input)
    vi.spyOn(purchaseService, 'updatePurchaseList').mockRejectedValue(apiError('PURCHASE_LIST_NAME_TAKEN', 'Já existe uma lista com este nome.', { name: 'Já existe uma lista com este nome.' }))
    const { api, form, save } = await setup(purchaseListDetail())
    form.values.name = 'Repetido'

    await save()
    await flushPromises()

    expect(api.feedback.value?.fields).toEqual({ name: 'Já existe uma lista com este nome.' })
    expect(document.activeElement).toBe(input.querySelector('input'))
    expect(form.values.name).toBe('Repetido')
  })

  it('shows PURCHASE_LIST_CHANGED as stale with the message of the server', async () => {
    // case 21
    vi.spyOn(purchaseService, 'updatePurchaseList').mockRejectedValue(apiError('PURCHASE_LIST_CHANGED', 'A lista foi alterada por outra pessoa.'))
    const { api, form, save } = await setup(purchaseListDetail())
    form.values.name = 'Outro'

    await save()

    expect(api.feedback.value).toMatchObject({ stale: true, alert: 'A lista foi alterada por outra pessoa.' })
  })

  it('puts ITEM_INACTIVE of item_ids.0 on the row of the first item and shows the alert', async () => {
    // case 22
    vi.spyOn(purchaseService, 'updatePurchaseList').mockRejectedValue(apiError('ITEM_INACTIVE', 'Insumo inativo.', { 'item_ids.0': 'Insumo inativo.' }))
    const { api, form, save } = await setup(purchaseListDetail())
    form.values.name = 'Outro'

    await save()

    const id = purchaseListDetail().items[0]!.item.id
    expect(api.feedback.value?.fields).toEqual({ [`items.${id}`]: 'Insumo inativo.' })
    expect(api.feedback.value?.alert).toBe('Revise os insumos marcados.')
  })

  it('puts PURCHASE_LIST_STARTS_IN_PAST on the "Começa em" field', async () => {
    // case 23
    vi.spyOn(purchaseService, 'updatePurchaseList').mockRejectedValue(apiError('PURCHASE_LIST_STARTS_IN_PAST', 'No passado.', { starts_on: 'No passado.' }, 422))
    const { api, form, save } = await setup(purchaseListDetail())
    form.setStartsOn('2026-12-28')

    await save()

    expect(api.feedback.value?.fields).toEqual({ startsOn: 'No passado.' })
  })

  it('remove deletes, clears the cache and goes to the lists with "Lista excluída."', async () => {
    // case 24
    const del = vi.spyOn(purchaseService, 'deletePurchaseList').mockResolvedValue(undefined)
    const { api, client } = await setup(purchaseListDetail())
    client.setQueryData(purchasingKeys.purchaseList(LIST_ID), purchaseListDetail())

    expect(await api.remove()).toBe(true)

    expect(del).toHaveBeenCalledWith(LIST_ID)
    expect(client.getQueryData(purchasingKeys.purchaseList(LIST_ID))).toBeUndefined()
    expect(allowNextLeave).toHaveBeenCalledOnce()
    expect(router.currentRoute.value.name).toBe('compras-listas')
    expect((router.options.history.state as { notice?: string }).notice).toBe(PURCHASE_LIST_DELETED_NOTICE)
  })

  it('remove with a 404 goes to the lists with "Esta lista já tinha sido excluída."', async () => {
    // case 24
    vi.spyOn(purchaseService, 'deletePurchaseList').mockRejectedValue(apiError('PURCHASE_LIST_NOT_FOUND', 'Não encontrada.', {}, 404))
    const { api } = await setup(purchaseListDetail())

    expect(await api.remove()).toBe(true)

    expect(router.currentRoute.value.name).toBe('compras-listas')
    expect((router.options.history.state as { notice?: string }).notice).toBe(PURCHASE_LIST_GONE_NOTICE)
  })

  it('remove with another error stays, with the message for the dialog', async () => {
    vi.spyOn(purchaseService, 'deletePurchaseList').mockRejectedValue(apiError('INTERNAL_ERROR', 'Erro inesperado.', {}, 500))
    const { api } = await setup(purchaseListDetail())

    expect(await api.remove()).toBe(false)

    expect(api.deleteError.value).toBe('Erro inesperado.')
    expect(router.currentRoute.value.name).toBe('compras-listas-editar')
  })

  it('a network error on save keeps the form and shows the message', async () => {
    // case 25
    vi.spyOn(purchaseService, 'updatePurchaseList').mockRejectedValue(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão com o servidor.'))
    const { api, form, save } = await setup(purchaseListDetail())
    form.values.name = 'Outro'

    await save()

    expect(api.feedback.value?.alert).toBe('Sem conexão com o servidor.')
    expect(form.values.name).toBe('Outro')
    expect(api.saving.value).toBe(false)
  })

  it('a 404 on save goes to the lists with the "já tinha sido excluída" notice', async () => {
    vi.spyOn(purchaseService, 'updatePurchaseList').mockRejectedValue(apiError('PURCHASE_LIST_NOT_FOUND', 'Não encontrada.', {}, 404))
    const { form, save } = await setup(purchaseListDetail())
    form.values.name = 'Outro'

    await save()

    expect(router.currentRoute.value.name).toBe('compras-listas')
    expect((router.options.history.state as { notice?: string }).notice).toBe(PURCHASE_LIST_GONE_NOTICE)
  })

  it('an edit without the token of the list does nothing (it never becomes a create)', async () => {
    const create = vi.spyOn(purchaseService, 'createPurchaseList')
    const update = vi.spyOn(purchaseService, 'updatePurchaseList')
    const { api, form } = await setup(purchaseListDetail())
    form.values.name = 'Outro'

    await api.save(form.snapshot(), form.baseline.value, null)

    expect(create).not.toHaveBeenCalled()
    expect(update).not.toHaveBeenCalled()
  })
})
