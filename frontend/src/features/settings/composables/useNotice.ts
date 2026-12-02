import { onScopeDispose, ref } from 'vue'

import { SETTINGS_NOTICE_MS } from '../constants'

/** A success notice that goes away by itself (the `say` of the team, Team 04). */
export function useNotice() {
  const notice = ref<string | null>(null)
  let timer: ReturnType<typeof setTimeout> | undefined

  function say(message: string): void {
    clearTimeout(timer)
    notice.value = message
    timer = setTimeout(() => (notice.value = null), SETTINGS_NOTICE_MS)
  }

  onScopeDispose(() => clearTimeout(timer))
  return { notice, say }
}
