import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { executionInProgress } from '../test-support/fixtures'
import type { ValidateBody } from '../schemas/review-actions.schema'
import { stockCountService } from '../service'
import { testRouter } from '../test-support/test-utils'
import { useValidateExecution } from './useValidateExecution'

const ID = executionInProgress().id
const BODY: ValidateBody = {
  purchases_attested: true,
  causes: [],
  accepted_surpluses: [],
  kept_surpluses: [],
  found_labels: [],
  discards: [],
  unread_labels: [],
  read_reversals: ['0b6f5a2e-7c1d-4e9a-9f3b-2d8c1a4e5f60'],
  password: 'senha-errada',
}

async function setup() {
  const router = testRouter()
  await router.push(`/contagem/execucoes/${ID}`)
  const client = new QueryClient()
  let api!: ReturnType<typeof useValidateExecution>
  const wrapper = mount(
    defineComponent({
      setup() {
        api = useValidateExecution()
        return () => h('div')
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } },
  )
  return { api, client, wrapper }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useValidateExecution', () => {
  it('shows "Senha incorreta." under the password and writes nothing on INVALID_PASSWORD (case 06)', async () => {
    // Stock-Count 32 §16 · case 06; Stock-Count 16 D5 (the wrong password refuses the whole validation)
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValueOnce(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }))
    const { api } = await setup()

    expect(await api.validate(ID, BODY)).toBe(false)
    expect(api.passwordError.value).toBe('Senha incorreta.')
    expect(api.error.value).toBeNull()
  })

  it('drops the password from the mutation cache when the screen leaves (gcTime 0)', async () => {
    // Stock-Count 32 §12: the password typed in the validation is not kept after the validation screen
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValueOnce(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }))
    const { api, client, wrapper } = await setup()

    await api.validate(ID, BODY)
    expect(client.getMutationCache().getAll()).toHaveLength(1)
    wrapper.unmount()
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(client.getMutationCache().getAll()).toHaveLength(0)
  })
})

/** The body of the review screen, with no password (the cases above send one). */
const REVIEW_BODY = { purchases_attested: true, causes: [], accepted_surpluses: [], kept_surpluses: [], found_labels: [], discards: [], unread_labels: [], read_reversals: [] }

/** Mounted at the review, with a spy on the invalidation of the queries. */
async function setupAtReview() {
  const router = testRouter()
  await router.push(`/contagem/execucoes/${ID}/conferencia`)
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useValidateExecution>
  mount(
    defineComponent({
      setup() {
        api = useValidateExecution()
        return () => h('div')
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } },
  )
  return { api, router, invalidate }
}

describe('useValidateExecution at the review', () => {
  it('validates and goes to the result with the notice', async () => {
    // Stock-Count 11 · case 26
    vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    const { api, router } = await setupAtReview()

    expect(await api.validate(ID, REVIEW_BODY)).toBe(true)
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-resultado')
    expect(router.options.history.state.notice).toBe('Contagem validada. O estoque foi baixado.')
  })

  it.each([
    [new ApiError(409, 'SURPLUS_WITHOUT_COST', 'x', {}, [{ field: 'items', message: 'Molho de Pimenta Artesanal' }]), 'Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.'],
    [new ApiError(409, 'COUNT_BALANCE_NEGATIVE', 'x', {}, [{ field: 'items', message: 'Molho de Pimenta Artesanal' }]), 'A baixa deixaria o estoque negativo. Peça a recontagem dos insumos.'],
    [new ApiError(422, 'ITEMS_PENDING', 'x'), 'Há itens sem medição. Conte todos ou peça ao administrador para excluir.'],
    [new ApiError(422, 'PENDING_ITEM_INVALID', 'Resolução informada para um item ou etiqueta que não faz parte desta contagem.'), 'Resolução informada para um item ou etiqueta que não faz parte desta contagem.'],
    [new ApiError(409, 'ALREADY_CORRECTED', 'Esta contagem já foi corrigida por CT-0032.'), 'Esta contagem já foi corrigida por CT-0032.'],
    [new Error('Network Error'), 'Não foi possível validar agora. Tente novamente.'],
  ])('keeps the message of a refused validation in the dialog (%s)', async (error, message) => {
    // Stock-Count 11 · case 27, Stock-Count 19 · case 21
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValue(error)
    const { api, router } = await setupAtReview()

    expect(await api.validate(ID, REVIEW_BODY)).toBe(false)
    expect(api.error.value).toBe(message)
    expect(router.currentRoute.value.name).toBe('contagem-conferencia')
    if (error instanceof ApiError && ['SURPLUS_WITHOUT_COST', 'COUNT_BALANCE_NEGATIVE'].includes(error.code)) {
      expect(api.refusedNames.value).toEqual(['Molho de Pimenta Artesanal'])
    }
  })

  it('turns a new pending into F06 and the purchases into the error of the box', async () => {
    // Stock-Count 19 · case 16
    vi.spyOn(stockCountService, 'validateExecution')
      .mockRejectedValueOnce(new ApiError(409, 'VALIDATION_PENDINGS', 'x', {}, [{ field: 'recount', message: 'Batata Inglesa' }]))
      .mockRejectedValueOnce(new ApiError(422, 'PURCHASES_NOT_ATTESTED', 'Confirme que todas as compras da janela estão lançadas.'))
    const { api, invalidate } = await setupAtReview()

    expect(await api.validate(ID, REVIEW_BODY)).toBe(false)
    expect(api.newPendings.value).toEqual([{ kind: 'recount', name: 'Batata Inglesa' }])
    expect(api.error.value).toBeNull()
    expect(invalidate).toHaveBeenCalled()

    expect(await api.validate(ID, { ...REVIEW_BODY, purchases_attested: false })).toBe(false)
    expect(api.newPendings.value).toBeNull()
    expect(api.purchasesError.value).toBe('Confirme que todas as compras da janela estão lançadas.')
    expect(api.error.value).toBeNull()
  })
})
