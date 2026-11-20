import { useRouter } from 'vue-router'

import { NEW_POSTING_ROUTE_NAME } from '../constants'
import { usePostingDraftStore } from '../store'

export const DRAFT_LOST_NOTICE = 'Os dados do envio se perderam ao recarregar a página. Envie o arquivo de novo.'

/**
 * The steps after the upload need its data, which lives only in memory (ADR-002): after a reload
 * they go back to the upload with a notice (Sales 11 §9.9). true when the draft is there; `any`
 * also takes the manual lines.
 */
export function usePostingDraftGuard(accepts: 'file' | 'any' = 'file'): boolean {
  const draft = usePostingDraftStore()
  if (draft.hasImport) return true
  // The review takes the manual entry too (Sales 14)
  if (accepts === 'any' && draft.source === 'manual' && draft.manualLines.length > 0) return true
  void useRouter().replace({ name: NEW_POSTING_ROUTE_NAME, state: { salesNotice: DRAFT_LOST_NOTICE } })
  return false
}
