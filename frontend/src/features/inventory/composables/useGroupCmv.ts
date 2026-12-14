import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { GROUP_CMV_FAILED_NOTICE, GROUP_CMV_FORBIDDEN_NOTICE, GROUP_GONE_NOTICE, inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { Group } from '../types'
import { groupCmvNotice } from '../utils'

/** What the screen shows after the change: the notice, and whether the group no longer exists. */
export type GroupCmvOutcome = { ok: true; group: Group; notice: string } | { ok: false; gone: boolean; notice: string }

/**
 * Marking or unmarking a group in the CMV (Inventory 51 §8.2). Every outcome comes back as data,
 * so the view only announces it: the errors have their own texts (§5) and none is thrown.
 */
export function useGroupCmv() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ groupId, value }: { groupId: string; value: boolean }) => inventoryService.setGroupCmv(groupId, value),
    gcTime: 0,
  })

  const reload = () => queryClient.invalidateQueries({ queryKey: inventoryKeys.all })

  async function set(group: Pick<Group, 'id' | 'name'>, value: boolean): Promise<GroupCmvOutcome> {
    try {
      const saved = await mutation.mutateAsync({ groupId: group.id, value })
      await reload()
      return { ok: true, group: saved, notice: groupCmvNotice(value, group.name) }
    } catch (error) {
      const { code } = toApiError(error)
      if (code === 'GROUP_NOT_FOUND') {
        await reload()
        return { ok: false, gone: true, notice: GROUP_GONE_NOTICE }
      }
      return { ok: false, gone: false, notice: code === 'FORBIDDEN_ROLE' ? GROUP_CMV_FORBIDDEN_NOTICE : GROUP_CMV_FAILED_NOTICE }
    } finally {
      mutation.reset()
    }
  }

  return { set, busy: computed(() => mutation.isPending.value) }
}
