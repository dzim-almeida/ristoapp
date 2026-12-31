import { ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { PREVIEW_DEBOUNCE_MS, PREVIEW_FAILED } from '../constants'
import { salesService } from '../service'
import type { PostingRequest, Preview } from '../types'

export interface PostingError {
  code: string
  message: string
  /** HTTP status; 0 = no answer. */
  status: number
  /** FILE_ALREADY_POSTED: the posting of the same file (Sales 11, revision 1). */
  postingId?: string
}

/** The errors of the review and of the posting; the page decides what to show by the code. */
export function toPostingError(failure: unknown, fallback: string): PostingError {
  const error = toApiError(failure)
  const shown = ['FILE_ALREADY_POSTED', 'PERIOD_INVALID', 'PERIOD_TOO_LONG', 'NOTHING_TO_POST', 'LINK_TARGET_INVALID', 'DUPLICATED_LINE']
  return {
    code: error.code,
    status: error.status,
    message: shown.includes(error.code) ? error.message : fallback,
    ...(error.code === 'FILE_ALREADY_POSTED' ? { postingId: error.details[0]?.field ?? undefined } : {}),
  }
}

/** What a review is of: the body sent and the key of what the admin sees. */
export interface PreviewRequest {
  body: PostingRequest
  partial: boolean
  signature: string
}

/**
 * The review of the one-page posting (Sales 37 §7.2): computed again after each change, 500 ms after
 * the last one when there is already a result on the screen. Only the last answer counts, and the
 * previous numbers stay while the new ones are computed.
 */
export function usePostingPreview() {
  const preview = shallowRef<Preview | null>(null)
  /** The request that `preview` answers. */
  const answered = shallowRef<PreviewRequest | null>(null)
  const loading = ref(false)
  const error = ref<PostingError | null>(null)
  let sequence = 0
  let timer: ReturnType<typeof setTimeout> | undefined

  async function run(request: PreviewRequest, mine: number): Promise<void> {
    try {
      const result = await salesService.previewPosting(request.body, { partial: request.partial })
      if (mine !== sequence) return
      preview.value = result
      answered.value = request
    } catch (failure) {
      if (mine !== sequence) return
      preview.value = null
      answered.value = null
      error.value = toPostingError(failure, PREVIEW_FAILED)
    } finally {
      if (mine === sequence) loading.value = false
    }
  }

  /** null = nothing can be computed: the numbers go. */
  function schedule(request: PreviewRequest | null): void {
    clearTimeout(timer)
    const mine = ++sequence
    error.value = null
    if (!request) {
      preview.value = null
      answered.value = null
      loading.value = false
      return
    }
    loading.value = true
    if (preview.value) timer = setTimeout(() => void run(request, mine), PREVIEW_DEBOUNCE_MS)
    else void run(request, mine)
  }

  function dispose(): void {
    clearTimeout(timer)
    sequence++
  }

  return { preview, answered, loading, error, schedule, dispose }
}
