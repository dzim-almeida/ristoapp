import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref, type Ref } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'

import { DRAFT_SAVED_NOTICE, PURCHASE_DISCARDED_NOTICE, PURCHASE_NOT_DRAFT_NOTICE, PURCHASE_PLACED_NOTICE } from '../constants'
import { line, purchase } from '../purchase.fixtures'
import { LIST_GONE_ON_SAVE } from '../constants'
import { purchaseService } from '../service'
import type { Purchase } from '../types'
import { usePurchaseDraftForm } from './usePurchaseDraftForm'
import { toPurchaseFeedback, useSavePurchaseDraft } from './useSavePurchaseDraft'

let router: Router
const stub = { render: () => null }
const announce = vi.fn()
const allowNextLeave = vi.fn()

async function setup(initial: Purchase | null, origin: string | null = null) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: stub },
      { path: '/compras/nova', name: 'compras-nova', component: stub },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: stub },
    ],
  })
  await router.push(initial ? `/compras/${initial.id}` : '/compras/nova')
  const source: Ref<Purchase | null> = ref(initial)
  const sourceListId = ref<string | null>(origin)
  let api!: ReturnType<typeof useSavePurchaseDraft>
  let form!: ReturnType<typeof usePurchaseDraftForm>
  const Host = defineComponent({
    setup() {
      form = usePurchaseDraftForm(source)
      api = useSavePurchaseDraft({ purchase: source, form, allowNextLeave, announce, sourceListId })
      return () => null
    },
  })
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const wrapper = mount(Host, { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } })
  await flushPromises()
  return { api, form, wrapper, client, source, sourceListId }
}

const apiError = (code: string, message = 'Falhou', fields: { field: string; message: string }[] = [], status = 409) =>
  new ApiError(status, code, message, Object.fromEntries(fields.map((each) => [each.field, each.message])), fields)

beforeEach(() => {
  announce.mockReset()
  allowNextLeave.mockReset()
})

afterEach(() => vi.restoreAllMocks())

describe('useSavePurchaseDraft (Purchasing 06 §8.5)', () => {
  it('creates on the first save and replaces the route to the saved purchase, freeing the leave guard', async () => {
    // case 25
    const create = vi.spyOn(purchaseService, 'createPurchase').mockResolvedValue(purchase())
    const { api, form } = await setup(null)
    form.values.name = 'Compra da semana'
    form.addLine(line())

    await api.save()

    expect(create).toHaveBeenCalledOnce()
    expect(allowNextLeave).toHaveBeenCalledOnce()
    expect(router.currentRoute.value.name).toBe('compras-compra')
    expect(router.currentRoute.value.params.purchaseId).toBe(purchase().id)
    expect(announce).toHaveBeenCalledWith(DRAFT_SAVED_NOTICE)
  })

  it('does not call the API for a clean draft and patches the full list with the token for a dirty one', async () => {
    // case 26
    const update = vi.spyOn(purchaseService, 'updatePurchase').mockResolvedValue(purchase({ name: 'Outro' }))
    const { api, form } = await setup(purchase())

    await api.save()
    expect(update).not.toHaveBeenCalled()

    form.values.name = 'Outro'
    await api.save()

    expect(update).toHaveBeenCalledOnce()
    const [id, body] = update.mock.calls[0]!
    expect(id).toBe(purchase().id)
    expect(body).toMatchObject({ expected_updated_at: purchase().updated_at, name: 'Outro' })
    expect(form.isDirty.value).toBe(false)
  })

  it('confirms with the new token after saving a dirty draft, and only confirms a clean one', async () => {
    // case 27
    const saved = purchase({ name: 'Outro', updated_at: '2026-12-18T18:00:00.000Z' })
    const update = vi.spyOn(purchaseService, 'updatePurchase').mockResolvedValue(saved)
    const confirm = vi.spyOn(purchaseService, 'confirmPurchase').mockResolvedValue({ ...saved, status: 'placed' })
    const { api, form } = await setup(purchase())

    await api.place()
    expect(update).not.toHaveBeenCalled()
    expect(confirm).toHaveBeenLastCalledWith(purchase().id, purchase().updated_at)

    form.values.name = 'Outro'
    await api.place()
    expect(update).toHaveBeenCalledOnce()
    expect(confirm).toHaveBeenLastCalledWith(purchase().id, saved.updated_at)
    expect(announce).toHaveBeenCalledWith(PURCHASE_PLACED_NOTICE)
  })

  it('maps field errors of the API to the lines', async () => {
    // case 28
    const update = vi.spyOn(purchaseService, 'updatePurchase')
    const { api, form } = await setup(purchase())
    form.values.name = 'Outro'

    update.mockRejectedValueOnce(apiError('VALIDATION_ERROR', 'Dados inválidos', [{ field: 'items.1.quantity', message: 'Quantidade inválida' }], 422))
    await api.save()
    expect(api.feedback.value?.fields).toEqual({ 'lines.1.quantity': 'Quantidade inválida' })

    update.mockRejectedValueOnce(apiError('SUPPLIER_NOT_LINKED', 'Fornecedor sem vínculo', [{ field: 'items.0.supplier_id', message: 'Sem vínculo' }], 422))
    await api.save()
    expect(api.feedback.value?.fields).toEqual({ 'lines.0.supplierId': 'Sem vínculo' })
    expect(form.values.name).toBe('Outro')
  })

  it('flags a stale draft and clears the feedback when reloaded', async () => {
    // case 29
    vi.spyOn(purchaseService, 'updatePurchase').mockRejectedValue(apiError('PURCHASE_CHANGED', 'Outra pessoa alterou'))
    const { api, form } = await setup(purchase())
    form.values.name = 'Outro'

    await api.save()
    expect(api.feedback.value).toMatchObject({ stale: true, alert: 'Outra pessoa alterou' })

    api.clearFeedback()
    expect(api.feedback.value).toBeNull()
  })

  it('refetches and warns when the purchase is no longer a draft, and shows the message of the API otherwise', async () => {
    // case 30
    const update = vi.spyOn(purchaseService, 'updatePurchase').mockRejectedValue(apiError('PURCHASE_NOT_DRAFT', 'x'))
    const { api, form, client } = await setup(purchase())
    const invalidate = vi.spyOn(client, 'invalidateQueries')
    form.values.name = 'Outro'

    await api.save()
    expect(api.feedback.value?.alert).toBe(PURCHASE_NOT_DRAFT_NOTICE)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['purchasing', 'purchase', purchase().id] })

    update.mockRejectedValue(apiError('PURCHASE_EMPTY', 'A compra precisa de ao menos um insumo.', [], 422))
    await api.save()
    expect(api.feedback.value?.alert).toBe('A compra precisa de ao menos um insumo.')
  })

  it('discards a saved draft with DELETE and goes back to the list with the notice; a never saved one calls nothing', async () => {
    // case 31
    const remove = vi.spyOn(purchaseService, 'discardPurchase').mockResolvedValue(undefined)
    const saved = await setup(purchase())
    await saved.api.discard()
    expect(remove).toHaveBeenCalledWith(purchase().id)
    expect(router.currentRoute.value.name).toBe('compras-lista')
    expect((router.options.history.state as { notice?: string }).notice).toBe(PURCHASE_DISCARDED_NOTICE)

    remove.mockClear()
    const fresh = await setup(null)
    await fresh.api.discard()
    expect(remove).not.toHaveBeenCalled()
    expect(router.currentRoute.value.name).toBe('compras-lista')
  })

  it('keeps the typed data when the form is invalid and does not call the API', async () => {
    const create = vi.spyOn(purchaseService, 'createPurchase')
    const { api, form } = await setup(null)

    await api.save()

    expect(create).not.toHaveBeenCalled()
    expect(api.feedback.value?.fields.name).toBeTruthy()
    expect(form.values.name).toBe('')
  })

  it('toPurchaseFeedback falls back to the message', () => {
    expect(toPurchaseFeedback(apiError('PURCHASE_NOT_FOUND')).notFound).toBe(true)
    expect(toPurchaseFeedback(apiError('SOMETHING', 'Algo'))).toMatchObject({ alert: 'Algo', fields: {} })
  })
})

describe('useSavePurchaseDraft with a source list (Purchasing 17 §8.4)', () => {
  const LIST_ID = '11111111-1111-4111-8111-111111111111'

  async function filled() {
    const created = await setup(null, LIST_ID)
    created.form.values.name = 'Hortifrúti da semana'
    created.form.addLine(line({ quantity: '2' }))
    return created
  }

  it('sends source_list_id on the first POST and never on the PATCH', async () => {
    // case 9
    const create = vi.spyOn(purchaseService, 'createPurchase').mockResolvedValue(purchase())
    const update = vi.spyOn(purchaseService, 'updatePurchase').mockResolvedValue(purchase())
    const { api, form } = await filled()

    await api.save()
    expect(create).toHaveBeenCalledWith(expect.objectContaining({ source_list_id: LIST_ID }))

    form.values.name = 'Outro'
    await api.save()
    expect(update).toHaveBeenCalledOnce()
    expect(update.mock.calls[0]![1]).not.toHaveProperty('source_list_id')
  })

  it('"Fazer compra" on an unsaved purchase creates with the origin and then confirms', async () => {
    // case 10
    const create = vi.spyOn(purchaseService, 'createPurchase').mockResolvedValue(purchase())
    const confirm = vi.spyOn(purchaseService, 'confirmPurchase').mockResolvedValue(purchase({ status: 'placed' }))
    const { api } = await filled()

    await api.place()

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ source_list_id: LIST_ID }))
    expect(confirm).toHaveBeenCalledWith(purchase().id, purchase().updated_at)
  })

  it('warns when the origin list was deleted, keeps the form and saves without the origin next time', async () => {
    // case 11
    const create = vi
      .spyOn(purchaseService, 'createPurchase')
      .mockRejectedValueOnce(apiError('PURCHASE_LIST_NOT_FOUND', 'Lista não encontrada', [{ field: 'source_list_id', message: 'Lista não encontrada' }], 404))
      .mockResolvedValueOnce(purchase())
    const { api, form, sourceListId } = await filled()

    await api.save()

    expect(api.feedback.value?.alert).toBe(LIST_GONE_ON_SAVE)
    expect(sourceListId.value).toBeNull()
    expect(form.values.name).toBe('Hortifrúti da semana')
    expect(form.lines.value).toHaveLength(1)

    await api.save()
    expect(create.mock.calls[1]![0]).not.toHaveProperty('source_list_id')
  })
})
