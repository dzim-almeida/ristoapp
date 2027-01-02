import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { authService } from '@/features/auth/service'
import { useAuthStore } from '@/features/auth/store'

import type { AddMemberFormValues } from '../schemas/add-member.schema'
import { teamService } from '../service'
import type { IssuedPassword } from '../types'
import { useAddMember } from './useAddMember'

const PASSWORD = 'K7QM-9XRT-4HWZ'

const ISSUED: IssuedPassword = {
  member: {
    id: '6b1f8c3e-2f4a-4c1b-9d2e-1a2b3c4d5e6f',
    user_id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    name: 'Fernanda Santos',
    email: 'fernanda.santos@exemplo.com',
    phone: null,
    role: 'cook',
    status: 'pending',
    joined_at: '2026-10-01T12:00:00Z',
    is_owner: false,
  },
  temporary_password: PASSWORD,
}

const VALUES: AddMemberFormValues = {
  email: ' fernanda.santos@exemplo.com ',
  name: ' Fernanda Santos ',
  phone: '',
  role: 'cook',
}

function apiError(status: number, code: string, field?: string): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const message = `Mensagem de ${code}.`
  const data = { success: false, error: { code, message, field: field ?? null, details: field ? [{ field, message }] : [] } }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

let router: Router
let queryClient: QueryClient

async function setup() {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/configuracoes/equipe', name: 'equipe', component: { render: () => null } },
      { path: '/configuracoes/equipe/novo', name: 'equipe-novo', component: { render: () => null } },
      { path: '/acesso-negado', name: 'forbidden', component: { render: () => null } },
    ],
  })
  await router.push('/configuracoes/equipe/novo')
  queryClient = new QueryClient()
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries').mockResolvedValue()
  let api!: ReturnType<typeof useAddMember>
  mount(
    defineComponent({
      setup() {
        api = useAddMember()
        return () => null
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  return { api, invalidate }
}

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Admin', email: 'admin@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
  })
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useAddMember', () => {
  it('keeps the issued password, reloads the team and clears the mutation', async () => {
    // cases 15 and 16
    const create = vi.spyOn(teamService, 'createMember').mockResolvedValue(ISSUED)
    const { api, invalidate } = await setup()

    expect(await api.submit(VALUES)).toBeNull()

    expect(create).toHaveBeenCalledWith({ email: 'fernanda.santos@exemplo.com', name: 'Fernanda Santos', phone: null, role: 'cook' })
    expect(api.issued.value).toEqual(ISSUED)
    expect(invalidate).toHaveBeenCalledWith(expect.objectContaining({ queryKey: ['team'] }))
    expect(api.isPending.value).toBe(false)
  })

  it('sends the phone with digits only', async () => {
    const create = vi.spyOn(teamService, 'createMember').mockResolvedValue(ISSUED)
    const { api } = await setup()

    await api.submit({ ...VALUES, phone: '(11) 98765-4321' })

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ phone: '11987654321' }))
  })

  it('leaves no trace of the password in the vue-query cache', async () => {
    // case 22
    vi.spyOn(teamService, 'createMember').mockResolvedValue(ISSUED)
    const { api } = await setup()

    await api.submit(VALUES)
    // gcTime 0 removes the reset mutation on the next turn of the event loop
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(queryClient.getMutationCache().getAll()).toHaveLength(0)
    expect(JSON.stringify(queryClient.getQueryCache().getAll().map((query) => query.state.data))).not.toContain(PASSWORD)
  })

  it('puts MEMBER_ALREADY_EXISTS under the e-mail, with the hint about a lost password', async () => {
    // case 17
    vi.spyOn(teamService, 'createMember').mockRejectedValue(apiError(409, 'MEMBER_ALREADY_EXISTS', 'email'))
    const { api } = await setup()

    const feedback = await api.submit(VALUES)

    expect(feedback).toEqual({
      alert: null,
      fields: {
        email:
          'Mensagem de MEMBER_ALREADY_EXISTS. Se você acabou de cadastrá-lo, gere uma nova senha provisória pela lista da equipe.',
      },
      focus: 'email',
    })
    expect(api.issued.value).toBeNull()
  })

  it('puts EMAIL_ALREADY_REGISTERED under the e-mail', async () => {
    // case 18
    vi.spyOn(teamService, 'createMember').mockRejectedValue(apiError(409, 'EMAIL_ALREADY_REGISTERED', 'email'))
    const { api } = await setup()

    expect(await api.submit(VALUES)).toEqual({
      alert: null,
      fields: { email: 'Mensagem de EMAIL_ALREADY_REGISTERED.' },
      focus: 'email',
    })
  })

  it('puts a 422 of the role under the cards', async () => {
    // case 19
    vi.spyOn(teamService, 'createMember').mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'role'))
    const { api } = await setup()

    expect(await api.submit(VALUES)).toEqual({ alert: null, fields: { role: 'Mensagem de VALIDATION_ERROR.' }, focus: 'role' })
  })

  it('shows a network error above the form', async () => {
    // case 20
    vi.spyOn(teamService, 'createMember').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const { api } = await setup()

    const feedback = await api.submit(VALUES)

    expect(feedback?.alert).toBeTruthy()
    expect(feedback?.fields).toEqual({})
  })

  it('shows OWNER_ONLY_ACTION above the form, with no field to blame', async () => {
    // Team 07, case 17
    vi.spyOn(teamService, 'createMember').mockRejectedValue(apiError(403, 'OWNER_ONLY_ACTION'))
    const { api } = await setup()

    expect(await api.submit({ ...VALUES, role: 'admin' })).toEqual({ alert: 'Mensagem de OWNER_ONLY_ACTION.', fields: {}, focus: null })
    expect(api.issued.value).toBeNull()
  })

  it('goes to "access denied" when the admin lost the role', async () => {
    vi.spyOn(teamService, 'createMember').mockRejectedValue(apiError(403, 'FORBIDDEN_ROLE'))
    vi.spyOn(authService, 'refresh').mockResolvedValue({
      access_token: 'access-2',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Admin', email: 'admin@ristoapp.com' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook', is_owner: false },
    })
    const { api } = await setup()

    expect(await api.submit(VALUES)).toBeNull()

    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it('drops the password and goes back to the list with a notice without it', async () => {
    // case 21
    vi.spyOn(teamService, 'createMember').mockResolvedValue(ISSUED)
    const { api } = await setup()
    await api.submit(VALUES)
    const replace = vi.spyOn(router, 'replace')

    await api.finish()

    expect(api.issued.value).toBeNull()
    expect(replace).toHaveBeenCalledWith({
      name: 'equipe',
      state: { teamNotice: 'Cadastro de Fernanda Santos concluído. No primeiro acesso, será pedida uma senha nova.' },
    })
    expect(JSON.stringify(replace.mock.calls)).not.toContain(PASSWORD)
    expect(router.currentRoute.value.name).toBe('equipe')
  })
})
