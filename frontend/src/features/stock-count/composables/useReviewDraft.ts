import { computed, onScopeDispose, ref, watch, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { REVIEW_DRAFT_DEBOUNCE_MS } from '../constants'
import { stockCountService } from '../service'
import type { SaveIndicatorState } from './useSaveTracker'
import type { useReviewState } from './useReviewState'

/**
 * Keeps the decisions of the review on the server (Stock-Count 65): read when the review opens, written
 * a moment after the last change, one write at a time. A version conflict loads the server's draft over
 * the screen; a failure only shows, it never holds the validation.
 */
export function useReviewDraft(executionId: Ref<string>, enabled: Ref<boolean>, state: ReturnType<typeof useReviewState>, onConflict: () => void) {
  const current = computed(() => JSON.stringify(state.snapshot()))
  const empty = current.value
  /** What the server holds, serialized; a different `current` is a change to save. */
  const stored = ref(empty)
  const status = ref<SaveIndicatorState>(null)
  const savedAt = ref<string | null>(null)
  /** Grows each time a draft replaces the decisions: the screen prunes them again. */
  const restores = ref(0)
  const unsaved = computed(() => current.value !== stored.value)

  let version: number | null = null
  // The count of the draft read: on leaving the screen the route no longer names it
  let loadedId = ''
  let serverWins = false
  let timer: ReturnType<typeof setTimeout> | undefined
  let running: Promise<void> | null = null

  function cancel(): void {
    clearTimeout(timer)
    timer = undefined
  }
  function schedule(): void {
    cancel()
    timer = setTimeout(() => void run(), REVIEW_DRAFT_DEBOUNCE_MS)
  }

  async function load(): Promise<void> {
    try {
      const id = executionId.value
      const out = await stockCountService.getReviewDraft(id)
      loadedId = id
      version = out.version
      savedAt.value = out.updated_at
      // Decisions taken while the draft could not be read stay, unless another screen wrote over them
      const keepLocal = !serverWins && current.value !== empty
      serverWins = false
      if (out.version > 0 && !keepLocal) {
        state.restore(out.draft)
        restores.value += 1
        stored.value = current.value
      } else {
        stored.value = out.version === 0 ? empty : JSON.stringify(out.draft)
      }
      status.value = out.version > 0 ? 'saved' : null
    } catch {
      status.value = 'error'
    }
  }

  async function save(): Promise<void> {
    const sent = current.value
    status.value = 'saving'
    try {
      const out = await stockCountService.saveReviewDraft(loadedId, { version: version!, draft: state.snapshot() })
      version = out.version
      stored.value = sent
      savedAt.value = out.updated_at
      status.value = 'saved'
    } catch (error) {
      if (toApiError(error).code !== 'REVIEW_DRAFT_VERSION_CONFLICT') {
        status.value = 'error'
        return
      }
      version = null
      serverWins = true
      onConflict()
      await load()
    }
  }

  /** Reads the draft if it was not read, then writes what changed. */
  async function run(): Promise<void> {
    cancel()
    while (running) await running
    if (!enabled.value) return
    running = (async () => {
      if (version === null) await load()
      else if (unsaved.value) await save()
    })()
    await running
    running = null
    // What changed during the write, or waited for the read, goes next
    if (version !== null && status.value !== 'error' && unsaved.value && timer === undefined) schedule()
  }

  watch(
    enabled,
    (on) => {
      if (!on) cancel()
      else if (version === null) void run()
      else if (unsaved.value) schedule()
    },
    { immediate: true },
  )
  watch(current, () => {
    if (!enabled.value) return
    if (unsaved.value) schedule()
    else cancel()
  })
  onScopeDispose(() => {
    cancel()
    if (enabled.value && version !== null && unsaved.value) void save()
  })

  /** Writes what still waits, before an action that reads the draft of the server (the recount). */
  async function flush(): Promise<void> {
    if (unsaved.value) await run()
    else if (running) await running
  }

  return { indicator: computed(() => status.value), savedAt, restores, unsaved, flush, retry: run }
}
