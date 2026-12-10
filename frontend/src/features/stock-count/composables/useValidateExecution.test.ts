import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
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
