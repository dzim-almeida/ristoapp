import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { GroupListEntry } from '../types'

/** Inactivate and reactivate a group (Stock-Count 08 §10): the notice of the page, or null. */
export function useSetGroupStatus() {
  const client = useQueryClient()
  const error = ref<string | null>(null)
  const mutation = useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) => stockCountService.setGroupStatus(id, isActive),
    // The overview and the routine form read the same groups
    onSuccess: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  async function setStatus(group: GroupListEntry, isActive: boolean): Promise<string | null> {
    error.value = null
    try {
      await mutation.mutateAsync({ id: group.id, isActive })
      return isActive ? 'Grupo reativado.' : 'Grupo inativado.'
    } catch {
      error.value = 'Não foi possível mudar a situação do grupo. Tente novamente.'
      return null
    }
  }

  return { setStatus, error, pending: mutation.isPending }
}
