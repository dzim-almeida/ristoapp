import { ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { OVERLAP_CHANGED, PREVIEW_FAILED } from '../constants'
import { salesService } from '../service'
import type { PostingRequest, Preview } from '../types'

/** Where an error of the review or the confirmation sends the admin back (Sales 14 §6). */
export type PostingErrorAction = 'retry' | 'back' | 'pairing' | 'upload' | 'open-posting' | 'recalculate'

export interface PostingError {
  code: string
  message: string
  action: PostingErrorAction
  /** FILE_ALREADY_POSTED: the posting of the same file (Sales 11, revision 1). */
  postingId?: string
}

/** The errors shared by the review and the confirmation; `fallback` for the network and 5xx. */
export function toPostingError(failure: unknown, fallback: string): PostingError {
  const error = toApiError(failure)
  switch (error.code) {
    case 'FILE_ALREADY_POSTED':
      return { code: error.code, message: error.message, action: 'open-posting', postingId: error.details[0]?.field ?? undefined }
    case 'PRODUCT_NOT_LINKED':
      return { code: error.code, message: 'Há produtos sem vínculo. Volte ao pareamento.', action: 'pairing' }
    case 'PERIOD_INVALID':
    case 'PERIOD_TOO_LONG':
      return { code: error.code, message: error.message, action: 'upload' }
    // A posting declared as other sales changed or is gone (Sales 29 §9)
    case 'OVERLAP_INVALID':
    case 'POSTING_NOT_FOUND':
      return { code: error.code, message: OVERLAP_CHANGED, action: 'recalculate' }
    case 'NOTHING_TO_POST':
    case 'LINK_TARGET_INVALID':
    case 'DUPLICATED_LINE':
      return { code: error.code, message: error.message, action: 'back' }
    default:
      return { code: error.code, message: fallback, action: 'retry' }
  }
}

/** The review (Sales 14 §8): computed once on entering, never again by itself (D1). */
export function usePostingPreview() {
  const preview = shallowRef<Preview | null>(null)
  const loading = ref(false)
  const error = ref<PostingError | null>(null)

  async function run(body: PostingRequest): Promise<void> {
    loading.value = true
    error.value = null
    try {
      preview.value = await salesService.previewPosting(body)
    } catch (failure) {
      error.value = toPostingError(failure, PREVIEW_FAILED)
    } finally {
      loading.value = false
    }
  }

  return { preview, loading, error, run }
}
