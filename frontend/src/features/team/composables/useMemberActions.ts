import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError, type ApiError } from '@/shared/api/errors'
import { normalizePhone } from '@/shared/utils/phone'

import { MEMBER_GONE_NOTICE, NOTICE_MS, ROLE_LABELS, SESSION_CUTOFF_TEXT, teamKeys } from '../constants'
import type { MemberProfileFormValues } from '../schemas/profile.schema'
import { teamService } from '../service'
import type { IssuedPassword, MemberAction, TeamMember } from '../types'

/** Action waiting for the confirmation dialog. */
interface PendingAction {
  action: Exclude<MemberAction, { kind: 'edit' } | { kind: 'reactivate' }>
  member: TeamMember
}

export interface Confirmation {
  title: string
  body: string
  confirmLabel: string
  tone: 'danger' | 'neutral'
}

type ProfileErrors = Partial<Record<keyof MemberProfileFormValues, string>>

/**
 * Every action of the team table in one place: one confirmation dialog, one
 * "Editar dados" dialog and one translation of the API errors (Team 04 §10).
 * No optimistic update: the order of the list and the counters depend on the
 * backend (active first, last admin), so the team queries are reloaded instead.
 */
export function useMemberActions() {
  const queryClient = useQueryClient()
  const router = useRouter()
  const auth = useAuthStore()

  const pending = shallowRef<PendingAction | null>(null)
  const editing = shallowRef<TeamMember | null>(null)
  const dialogError = ref<string | null>(null)
  const profileErrors = ref<ProfileErrors>({})
  const notice = ref<string | null>(null)
  const errorNotice = ref<string | null>(null)
  /** New temporary password, only while its dialog is open (Team 05 §9.3). */
  const issued = shallowRef<IssuedPassword | null>(null)
  /** Counts the deletions: the view moves the focus, a composable never touches the DOM. */
  const removals = ref(0)

  // gcTime 0 and reset() after each action: nothing of an action stays in the cache.
  // The new password is not even the mutation data: the work stores it in `issued`
  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  // --- notices: success, or the refusal of an action without a dialog -------------------
  let noticeTimer: ReturnType<typeof setTimeout> | undefined

  /** One notice at a time: each one replaces the other, with a single timer. */
  function show(target: typeof notice, message: string): void {
    clearTimeout(noticeTimer)
    notice.value = null
    errorNotice.value = null
    target.value = message
    noticeTimer = setTimeout(() => (target.value = null), NOTICE_MS)
  }

  const say = (message: string) => show(notice, message)

  onScopeDispose(() => clearTimeout(noticeTimer))

  async function reload(): Promise<void> {
    await queryClient.invalidateQueries({ queryKey: teamKeys.all })
  }

  // --- confirmation texts (Team 04 §10.1) --------------------------------------------
  const confirmation = computed<Confirmation | null>(() => {
    if (!pending.value) return null
    const { action, member } = pending.value
    switch (action.kind) {
      case 'change-role':
        return {
          title: `Alterar o cargo de ${member.name} para ${ROLE_LABELS[action.role]}?`,
          body: `As permissões mudam no próximo acesso dele, ${SESSION_CUTOFF_TEXT}.`,
          confirmLabel: 'Alterar cargo',
          tone: 'neutral',
        }
      case 'deactivate':
        return {
          title: `Desativar o acesso de ${member.name}?`,
          body: `Ele não consegue mais entrar e sai do sistema ${SESSION_CUTOFF_TEXT}. Você pode reativar depois.`,
          confirmLabel: 'Desativar',
          tone: 'danger',
        }
      case 'delete':
        return {
          title: `Excluir ${member.name} da equipe?`,
          body: 'O cadastro e a senha provisória são apagados, e o e-mail fica livre para um novo cadastro.',
          confirmLabel: 'Excluir',
          tone: 'danger',
        }
      case 'reset-password': {
        // The backend allows it for an inactive member, who still cannot enter (Team 05 D7)
        const stillInactive = member.status === 'inactive' ? ' O acesso continua desativado até você reativá-lo.' : ''
        return {
          title: `Gerar nova senha provisória para ${member.name}?`,
          body: `A senha atual deixa de funcionar e ${member.name} sai do sistema em todos os aparelhos. No próximo acesso, será preciso criar uma senha nova.${stillInactive}`,
          confirmLabel: 'Gerar senha',
          tone: 'danger',
        }
      }
    }
    return null
  })

  // --- errors (Team 04 §10.4) ----------------------------------------------------------
  /** Handles what every action shares; returns the message to show inside the dialog. */
  async function handleError(error: ApiError): Promise<string | null> {
    switch (error.code) {
      case 'MEMBER_NOT_FOUND':
        pending.value = null
        editing.value = null
        say(MEMBER_GONE_NOTICE)
        await reload()
        return null
      case 'MEMBER_ALREADY_VERIFIED':
        // The member did the first access meanwhile: the list shows them active again
        await reload()
        return error.message
      case 'OWNER_PROTECTED':
      case 'OWNER_ONLY_ACTION':
        // The list on screen is older than the owner rules: reloaded, the row shows the lock
        await reload()
        return error.message
      case 'FORBIDDEN_ROLE':
        // The admin lost the role: a fresh session tells, and the guard shows access denied
        try {
          await auth.refresh()
        } catch {
          return null // the session dropped: the auth guard goes to the login
        }
        if (!auth.hasRole('admin')) {
          pending.value = null
          editing.value = null
          await router.replace({ name: 'forbidden' })
          return null
        }
        return error.message
      default:
        // LAST_ADMIN_CANNOT_BE_REMOVED, CANNOT_MODIFY_SELF, network, 5xx
        return error.message
    }
  }

  async function run(work: () => Promise<unknown>): Promise<boolean> {
    dialogError.value = null
    try {
      await mutation.mutateAsync(work)
      return true
    } catch (error) {
      dialogError.value = await handleError(toApiError(error))
      return false
    } finally {
      mutation.reset()
    }
  }

  // --- actions -------------------------------------------------------------------------
  function request(action: MemberAction, member: TeamMember): void {
    if (busy.value) return
    dialogError.value = null
    errorNotice.value = null
    switch (action.kind) {
      case 'edit':
        profileErrors.value = {}
        editing.value = member
        return
      case 'reactivate':
        // Undone with one click and takes no access away: no confirmation (Team 04 D6)
        void (async () => {
          if (await run(() => teamService.changeStatus(member.id, true))) {
            say(`O acesso de ${member.name} foi reativado.`)
            await reload()
          } else if (dialogError.value) {
            // No dialog is open to show it (Team 07, revision 1)
            show(errorNotice, dialogError.value)
            dialogError.value = null
          }
        })()
        return
      default:
        pending.value = { action, member }
    }
  }

  async function confirm(): Promise<void> {
    const current = pending.value
    if (!current || busy.value) return
    const { action, member } = current
    const work = {
      'change-role': () => teamService.changeRole(member.id, action.kind === 'change-role' ? action.role : member.role),
      deactivate: () => teamService.changeStatus(member.id, false),
      delete: () => teamService.deleteMember(member.id),
      'reset-password': async () => {
        issued.value = await teamService.resetPassword(member.id)
      },
    }[action.kind]

    if (!(await run(work))) return
    pending.value = null
    if (action.kind === 'change-role') say(`${member.name} agora é ${ROLE_LABELS[action.role]}.`)
    if (action.kind === 'deactivate') say(`O acesso de ${member.name} foi desativado.`)
    if (action.kind === 'delete') {
      say(`${member.name} foi excluído da equipe.`)
      removals.value += 1
    }
    await reload()
  }

  /** "Concluir e Fechar" of the new password: the password goes away, only the name stays. */
  function finishPassword(): void {
    const name = issued.value?.member.name
    issued.value = null
    if (name) say(`Nova senha provisória de ${name} emitida.`)
  }

  /** The session dropped or the role changed with the dialog open. */
  function discardPassword(): void {
    issued.value = null
  }

  function cancel(): void {
    if (busy.value) return
    pending.value = null
    dialogError.value = null
  }

  async function saveProfile(values: MemberProfileFormValues): Promise<void> {
    const member = editing.value
    if (!member || busy.value) return
    const body = { name: values.name.trim(), phone: normalizePhone(values.phone) || null }
    // Nothing changed: close without calling the API
    if (body.name === member.name && body.phone === member.phone) {
      editing.value = null
      return
    }
    profileErrors.value = {}
    try {
      await mutation.mutateAsync(() => teamService.updateProfile(member.id, body))
      editing.value = null
      say(`Os dados de ${body.name} foram atualizados.`)
      await reload()
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'VALIDATION_ERROR' && (apiError.fields.name || apiError.fields.phone)) {
        profileErrors.value = { name: apiError.fields.name, phone: apiError.fields.phone }
        if (!profileErrors.value.name) delete profileErrors.value.name
        if (!profileErrors.value.phone) delete profileErrors.value.phone
        return
      }
      dialogError.value = await handleError(apiError)
    } finally {
      mutation.reset()
    }
  }

  function closeEdit(): void {
    if (busy.value) return
    editing.value = null
    dialogError.value = null
    profileErrors.value = {}
  }

  return {
    // confirmation dialog
    confirmOpen: computed(() => pending.value !== null),
    confirmation,
    confirm,
    cancel,
    // "Editar dados"
    editing,
    profileErrors,
    saveProfile,
    closeEdit,
    // new temporary password (Team 05 §10)
    issued,
    finishPassword,
    discardPassword,
    // shared
    request,
    /** Success notice brought from another page (the registration, Team 05 §9.1). */
    announce: say,
    busy,
    dialogError,
    notice,
    errorNotice,
    removals,
  }
}
