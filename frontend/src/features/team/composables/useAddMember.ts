import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, shallowRef } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError, type ApiError } from '@/shared/api/errors'
import { normalizePhone } from '@/shared/utils/phone'

import { ADD_MEMBER_FIELD_ORDER, LOST_PASSWORD_HINT, teamKeys } from '../constants'
import type { AddMemberFormValues } from '../schemas/add-member.schema'
import { teamService } from '../service'
import type { AddMemberPayload, IssuedPassword, MemberRole } from '../types'

type FormField = (typeof ADD_MEMBER_FIELD_ORDER)[number]

/** What the form shows after a failed registration; the form only displays it. */
export interface AddMemberFeedback {
  /** General message above the form (network, 5xx...); null when it is about fields. */
  alert: string | null
  fields: Partial<Record<FormField, string>>
  /** First field with an error, in screen order. */
  focus: FormField | null
}

function toPayload(values: AddMemberFormValues): AddMemberPayload {
  return {
    email: values.email.trim(),
    name: values.name.trim(),
    phone: normalizePhone(values.phone) || null,
    // The schema refused null before the submit
    role: values.role as MemberRole,
  }
}

function toFeedback(error: ApiError): AddMemberFeedback {
  const fields: AddMemberFeedback['fields'] = {}
  for (const field of ADD_MEMBER_FIELD_ORDER) {
    if (error.fields[field]) fields[field] = error.fields[field]
  }
  if (error.code === 'MEMBER_ALREADY_EXISTS' || error.code === 'EMAIL_ALREADY_REGISTERED') {
    fields.email = error.message
  }
  // The member may exist with the password lost on the way: the hint shows the way out
  if (error.code === 'MEMBER_ALREADY_EXISTS') fields.email = `${error.message} ${LOST_PASSWORD_HINT}`

  const focus = ADD_MEMBER_FIELD_ORDER.find((field) => fields[field]) ?? null
  return { alert: focus ? null : error.message, fields, focus }
}

/**
 * Sends the registration and keeps the temporary password only while its dialog is
 * open (Team 05 §9.3): never in the vue-query cache, a store, the URL or the history.
 */
export function useAddMember() {
  const queryClient = useQueryClient()
  const router = useRouter()
  const auth = useAuthStore()

  const mutation = useMutation({ mutationFn: (payload: AddMemberPayload) => teamService.createMember(payload), gcTime: 0 })
  const issued = shallowRef<IssuedPassword | null>(null)

  /** null: done (the dialog opens) or the session moved elsewhere; otherwise what to show. */
  async function submit(values: AddMemberFormValues): Promise<AddMemberFeedback | null> {
    try {
      issued.value = await mutation.mutateAsync(toPayload(values))
      // refetchType none: the list refetches when it mounts again, and the e-mail
      // check of this page does not turn into "already member" behind the dialog
      void queryClient.invalidateQueries({ queryKey: teamKeys.all, refetchType: 'none' })
      return null
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'FORBIDDEN_ROLE' && (await lostTheRole())) return null
      return toFeedback(apiError)
    } finally {
      mutation.reset() // the password does not stay in the mutation cache (decision 26)
    }
  }

  /** The admin lost the role meanwhile: a fresh session tells, and the page shows access denied. */
  async function lostTheRole(): Promise<boolean> {
    try {
      await auth.refresh()
    } catch {
      return true // the session dropped: the auth guard goes to the login
    }
    if (auth.hasRole('admin')) return false
    await router.replace({ name: 'forbidden' })
    return true
  }

  async function finish(): Promise<void> {
    const name = issued.value?.member.name
    issued.value = null // drops the password before leaving
    // Without gender: the system does not know it (Team 05 §9.1)
    await router.replace({
      name: 'equipe',
      state: { teamNotice: `Cadastro de ${name} concluído. No primeiro acesso, será pedida uma senha nova.` },
    })
  }

  /** The session dropped or the role changed with the dialog open: the password goes away. */
  function discard(): void {
    issued.value = null
  }

  return { submit, finish, discard, issued, isPending: computed(() => mutation.isPending.value) }
}
