import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { accountKeys } from '../constants'
import { authService } from '../service'
import type { MySession } from '../types'
import { useAccountNotice } from './useAccountNotice'

/** The ending waiting for a confirmation (dialogs sessao-um and sessao-todas). */
export type PendingEnd = { kind: 'one'; session: MySession } | { kind: 'others' }

/** The sessions of the account and their ending (Auth 23 §4.3). */
export function useMySessions() {
  const queryClient = useQueryClient()
  const { notice, say } = useAccountNotice()
  const sessions = useQuery({ queryKey: accountKeys.sessions(), queryFn: () => authService.listSessions() })
  const pending = shallowRef<PendingEnd | null>(null)
  const error = ref<string | null>(null)
  const mutation = useMutation({ mutationFn: (run: () => Promise<void>) => run(), gcTime: 0 })

  const reload = () => queryClient.invalidateQueries({ queryKey: accountKeys.sessions() })

  function ask(end: PendingEnd): void {
    error.value = null
    pending.value = end
  }

  function cancel(): void {
    if (!mutation.isPending.value) pending.value = null
  }

  async function confirm(): Promise<void> {
    const end = pending.value
    if (!end) return
    try {
      await mutation.mutateAsync(async () => {
        if (end.kind === 'one') {
          await authService.endSession(end.session.id)
          say('Sessão encerrada.')
        } else {
          const { ended } = await authService.endOtherSessions()
          say(ended === 0 ? 'Não havia outras sessões abertas.' : 'As outras sessões foram encerradas.')
        }
      })
    } catch (caught) {
      const apiError = toApiError(caught)
      // It had already ended (expired, or ended elsewhere): only the list is out of date
      if (apiError.code !== 'SESSION_NOT_FOUND') error.value = apiError.message
    } finally {
      mutation.reset()
      pending.value = null
      await reload()
    }
  }

  return {
    sessions,
    pending,
    error,
    notice,
    busy: computed(() => mutation.isPending.value),
    ask,
    cancel,
    confirm,
  }
}
