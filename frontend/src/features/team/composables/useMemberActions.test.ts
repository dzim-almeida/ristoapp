import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'

import { teamService } from '../service'
import type { TeamMember } from '../types'
import { useMemberActions } from './useMemberActions'

const MARCOS: TeamMember = {
  id: '6b1f8c3e-2f4a-4c1b-9d2e-1a2b3c4d5e6f',
  user_id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Marcos Silva',
  email: 'marcos.silva@ristoapp.com',
  phone: '11987654321',
  role: 'stockist',
  status: 'active',
  joined_at: '2024-08-20T12:00:00Z',
  is_owner: false,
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
      { path: '/acesso-negado', name: 'forbidden', component: { render: () => null } },
    ],
  })
  await router.push('/configuracoes/equipe')
  queryClient = new QueryClient()
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries').mockResolvedValue()
  let api!: ReturnType<typeof useMemberActions>
  mount(
    defineComponent({
      setup() {
        api = useMemberActions()
        return () => null
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  return { api, invalidate, queryClient }
}

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useMemberActions', () => {
  it('asks to confirm a role change and sends nothing before', async () => {
    // case 36
    const change = vi.spyOn(teamService, 'changeRole')
    const { api } = await setup()

    api.request({ kind: 'change-role', role: 'cook' }, MARCOS)

    expect(api.confirmOpen.value).toBe(true)
    expect(api.confirmation.value?.title).toBe('Alterar o cargo de Marcos Silva para Cozinheiro?')
    expect(api.confirmation.value?.tone).toBe('neutral')
    expect(change).not.toHaveBeenCalled()
  })

  it('changes the role on confirm, reloads the team and says it', async () => {
    // case 37
    const change = vi.spyOn(teamService, 'changeRole').mockResolvedValue({ ...MARCOS, role: 'cook' })
    const { api, invalidate } = await setup()
    api.request({ kind: 'change-role', role: 'cook' }, MARCOS)

    await api.confirm()

    expect(change).toHaveBeenCalledWith(MARCOS.id, 'cook')
    expect(api.confirmOpen.value).toBe(false)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['team'] })
    expect(api.notice.value).toBe('Marcos Silva agora é Cozinheiro.')
  })

  it('keeps the dialog open with the last-admin error', async () => {
    // case 38
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(apiError(409, 'LAST_ADMIN_CANNOT_BE_REMOVED'))
    const { api, invalidate } = await setup()
    api.request({ kind: 'deactivate' }, MARCOS)

    await api.confirm()

    expect(api.confirmOpen.value).toBe(true)
    expect(api.dialogError.value).toBe('Mensagem de LAST_ADMIN_CANNOT_BE_REMOVED.')
    expect(invalidate).not.toHaveBeenCalled()
  })

  it('reactivates without a confirmation', async () => {
    // case 39
    const change = vi.spyOn(teamService, 'changeStatus').mockResolvedValue({ ...MARCOS, status: 'active' })
    const { api } = await setup()

    api.request({ kind: 'reactivate' }, { ...MARCOS, status: 'inactive' })
    await flushPromises()

    expect(change).toHaveBeenCalledWith(MARCOS.id, true)
    expect(api.confirmOpen.value).toBe(false)
    expect(api.notice.value).toBe('O acesso de Marcos Silva foi reativado.')
  })

  it('deletes a pending member and signals the removal for the focus', async () => {
    // case 40
    const remove = vi.spyOn(teamService, 'deleteMember').mockResolvedValue()
    const { api } = await setup()
    api.request({ kind: 'delete' }, { ...MARCOS, status: 'pending' })

    await api.confirm()

    expect(remove).toHaveBeenCalledWith(MARCOS.id)
    expect(api.removals.value).toBe(1)
    expect(api.notice.value).toBe('Marcos Silva foi excluído da equipe.')
  })

  it('shows MEMBER_ALREADY_VERIFIED in the dialog and reloads the list', async () => {
    // case 41
    vi.spyOn(teamService, 'deleteMember').mockRejectedValue(apiError(409, 'MEMBER_ALREADY_VERIFIED'))
    const { api, invalidate } = await setup()
    api.request({ kind: 'delete' }, { ...MARCOS, status: 'pending' })

    await api.confirm()

    expect(api.dialogError.value).toBe('Mensagem de MEMBER_ALREADY_VERIFIED.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['team'] })
  })

  // Team 07, cases 12 and 13: the list on screen is older than the owner rules
  it.each(['OWNER_PROTECTED', 'OWNER_ONLY_ACTION'])('shows %s in the dialog and reloads the list', async (code) => {
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(apiError(403, code))
    const { api, invalidate } = await setup()
    api.request({ kind: 'deactivate' }, MARCOS)

    await api.confirm()

    expect(api.confirmOpen.value).toBe(true)
    expect(api.dialogError.value).toBe(`Mensagem de ${code}.`)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['team'] })
  })

  it.each(['OWNER_PROTECTED', 'OWNER_ONLY_ACTION'])('shows %s in "Editar dados" and reloads the list', async (code) => {
    // Team 07, cases 12 and 13 on the other dialog
    vi.spyOn(teamService, 'updateProfile').mockRejectedValue(apiError(403, code))
    const { api, invalidate } = await setup()
    api.request({ kind: 'edit' }, MARCOS)

    await api.saveProfile({ name: 'Marcos Souza', phone: '' })

    expect(api.editing.value).toEqual(MARCOS)
    expect(api.dialogError.value).toBe(`Mensagem de ${code}.`)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['team'] })
  })

  it('closes the dialog and reloads on MEMBER_NOT_FOUND', async () => {
    // case 42
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(apiError(404, 'MEMBER_NOT_FOUND'))
    const { api, invalidate } = await setup()
    api.request({ kind: 'deactivate' }, MARCOS)

    await api.confirm()

    expect(api.confirmOpen.value).toBe(false)
    expect(api.notice.value).toBe('Este colaborador não está mais na equipe. A lista foi atualizada.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['team'] })
  })

  it('renews the session on FORBIDDEN_ROLE and shows access denied to a non-admin', async () => {
    // case 43
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(apiError(403, 'FORBIDDEN_ROLE'))
    const { api } = await setup()
    const auth = useAuthStore()
    vi.spyOn(auth, 'refresh').mockImplementation(async () => {
      auth.company = { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook', is_owner: false }
      return 'token'
    })
    api.request({ kind: 'deactivate' }, MARCOS)

    await api.confirm()
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it('is busy while an action runs', async () => {
    // case 44
    let finish!: () => void
    vi.spyOn(teamService, 'changeStatus').mockReturnValue(new Promise((resolve) => (finish = () => resolve(MARCOS))))
    const { api } = await setup()
    api.request({ kind: 'deactivate' }, MARCOS)

    const running = api.confirm()
    await flushPromises()
    expect(api.busy.value).toBe(true)

    finish()
    await running
    expect(api.busy.value).toBe(false)
  })

  it('hides the success notice after 6 seconds', async () => {
    // case 45
    vi.useFakeTimers()
    vi.spyOn(teamService, 'changeStatus').mockResolvedValue(MARCOS)
    const { api } = await setup()
    api.request({ kind: 'reactivate' }, { ...MARCOS, status: 'inactive' })
    await flushPromises()
    expect(api.notice.value).not.toBeNull()

    await vi.advanceTimersByTimeAsync(6000)

    expect(api.notice.value).toBeNull()
  })
})

// Team 07, revision 1: "Reativar acesso" opens no dialog, so its refusal is a notice
describe('useMemberActions — refused reactivation', () => {
  const INACTIVE: TeamMember = { ...MARCOS, status: 'inactive' }
  const NETWORK = new AxiosError('Network Error', 'ERR_NETWORK')

  async function reactivate(api: ReturnType<typeof useMemberActions>): Promise<void> {
    api.request({ kind: 'reactivate' }, INACTIVE)
    await flushPromises()
  }

  it.each(['OWNER_PROTECTED', 'OWNER_ONLY_ACTION'])('says the %s message and reloads the list', async (code) => {
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(apiError(403, code))
    const { api, invalidate } = await setup()

    await reactivate(api)

    expect(api.errorNotice.value).toBe(`Mensagem de ${code}.`)
    expect(api.notice.value).toBeNull()
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['team'] })
  })

  it('says a network failure', async () => {
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(NETWORK)
    const { api } = await setup()

    await reactivate(api)

    expect(api.errorNotice.value).toBe(toApiError(NETWORK).message)
  })

  it('clears the error on the next action', async () => {
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(NETWORK)
    const { api } = await setup()
    await reactivate(api)

    api.request({ kind: 'deactivate' }, MARCOS)

    expect(api.errorNotice.value).toBeNull()
  })

  it('shows one notice at a time', async () => {
    const change = vi.spyOn(teamService, 'changeStatus').mockResolvedValue(MARCOS)
    const { api } = await setup()
    await reactivate(api)
    expect(api.notice.value).not.toBeNull()

    change.mockRejectedValue(NETWORK)
    await reactivate(api)
    expect(api.notice.value).toBeNull()

    // A notice that is not an action of the table (the registration) also replaces it
    api.announce('Cadastro concluído.')
    expect(api.errorNotice.value).toBeNull()
  })

  it('hides the error after 6 seconds', async () => {
    vi.useFakeTimers()
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(NETWORK)
    const { api } = await setup()
    await reactivate(api)
    expect(api.errorNotice.value).not.toBeNull()

    await vi.advanceTimersByTimeAsync(6000)

    expect(api.errorNotice.value).toBeNull()
  })

  it('keeps the usual notice for a member who left the team', async () => {
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(apiError(404, 'MEMBER_NOT_FOUND'))
    const { api } = await setup()

    await reactivate(api)

    expect(api.errorNotice.value).toBeNull()
    expect(api.notice.value).toBe('Este colaborador não está mais na equipe. A lista foi atualizada.')
  })
})

describe('useMemberActions — Editar dados', () => {
  it('sends phone null when the phone is erased', async () => {
    // case 47
    const update = vi.spyOn(teamService, 'updateProfile').mockResolvedValue({ ...MARCOS, phone: null })
    const { api } = await setup()
    api.request({ kind: 'edit' }, MARCOS)

    await api.saveProfile({ name: ' Marcos Silva ', phone: '' })

    expect(update).toHaveBeenCalledWith(MARCOS.id, { name: 'Marcos Silva', phone: null })
    expect(api.editing.value).toBeNull()
    expect(api.notice.value).toBe('Os dados de Marcos Silva foram atualizados.')
  })

  it('closes without calling the API when nothing changed', async () => {
    // case 48
    const update = vi.spyOn(teamService, 'updateProfile')
    const { api } = await setup()
    api.request({ kind: 'edit' }, MARCOS)

    await api.saveProfile({ name: 'Marcos Silva', phone: '(11) 98765-4321' })

    expect(update).not.toHaveBeenCalled()
    expect(api.editing.value).toBeNull()
  })

  it('shows a 422 of the phone under the field, with the dialog open', async () => {
    // case 49
    vi.spyOn(teamService, 'updateProfile').mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'phone'))
    const { api } = await setup()
    api.request({ kind: 'edit' }, MARCOS)

    await api.saveProfile({ name: 'Marcos Silva', phone: '(11) 3412-5678' })

    expect(api.profileErrors.value).toEqual({ phone: 'Mensagem de VALIDATION_ERROR.' })
    expect(api.editing.value).toEqual(MARCOS)
  })

  // --- Team 05 §10: "Gerar nova senha provisória" ----------------------------------------

  const ISSUED = { member: MARCOS, temporary_password: 'K7QM-9XRT-4HWZ' }

  it('confirms, issues a new password and opens its dialog (Team 05)', async () => {
    // Team 05, case 37
    const reset = vi.spyOn(teamService, 'resetPassword').mockResolvedValue(ISSUED)
    const { api, invalidate } = await setup()
    api.request({ kind: 'reset-password' }, MARCOS)

    expect(api.confirmation.value).toEqual({
      title: 'Gerar nova senha provisória para Marcos Silva?',
      body: 'A senha atual deixa de funcionar e Marcos Silva sai do sistema em todos os aparelhos. No próximo acesso, será preciso criar uma senha nova.',
      confirmLabel: 'Gerar senha',
      tone: 'danger',
    })

    await api.confirm()

    expect(reset).toHaveBeenCalledWith(MARCOS.id)
    expect(api.confirmOpen.value).toBe(false)
    expect(api.issued.value).toEqual(ISSUED)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['team'] })
  })

  it('tells that an inactive member stays inactive (Team 05)', async () => {
    // Team 05, case 38
    const { api } = await setup()

    api.request({ kind: 'reset-password' }, { ...MARCOS, status: 'inactive' })

    expect(api.confirmation.value?.body).toContain('O acesso continua desativado até você reativá-lo.')
  })

  it('closes the confirmation on MEMBER_NOT_FOUND (Team 05)', async () => {
    // Team 05, case 39
    vi.spyOn(teamService, 'resetPassword').mockRejectedValue(apiError(404, 'MEMBER_NOT_FOUND'))
    const { api } = await setup()
    api.request({ kind: 'reset-password' }, MARCOS)

    await api.confirm()

    expect(api.confirmOpen.value).toBe(false)
    expect(api.issued.value).toBeNull()
    expect(api.notice.value).toBe('Este colaborador não está mais na equipe. A lista foi atualizada.')
  })

  it('drops the password on "Concluir e Fechar" and says it (Team 05)', async () => {
    // Team 05, case 40
    vi.spyOn(teamService, 'resetPassword').mockResolvedValue(ISSUED)
    const { api, queryClient: client } = await setup()
    api.request({ kind: 'reset-password' }, MARCOS)
    await api.confirm()

    api.finishPassword()
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(api.issued.value).toBeNull()
    expect(api.notice.value).toBe('Nova senha provisória de Marcos Silva emitida.')
    expect(client.getMutationCache().getAll()).toHaveLength(0)
  })
})
