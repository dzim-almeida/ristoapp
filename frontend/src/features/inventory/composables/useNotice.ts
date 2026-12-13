import { onScopeDispose, ref } from 'vue'

import { NOTICE_MS } from '../constants'

/**
 * The floating notice after an action (as Team 04 §10.3): it clears itself after NOTICE_MS.
 * Shared by the group list and the group detail (Inventory 48 §11).
 */
export function useNotice() {
  const notice = ref<string | null>(null)
  const noticeTone = ref<'success' | 'danger'>('success')
  let timer: ReturnType<typeof setTimeout> | undefined

  function announce(message: string, tone: 'success' | 'danger' = 'success'): void {
    clearTimeout(timer)
    notice.value = message
    noticeTone.value = tone
    timer = setTimeout(() => (notice.value = null), NOTICE_MS)
  }

  onScopeDispose(() => clearTimeout(timer))

  return { notice, noticeTone, announce }
}
