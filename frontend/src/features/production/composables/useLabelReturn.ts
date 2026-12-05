// "Devolver" of a reading (Production 21 §9.4): in the closing dialogs, the order and the lot. The
// whole lot gives back what is left of the reading; the admin past the limit sends the password
// and a justification (count decision 139).
import { useMutation, useQueryClient } from '@tanstack/vue-query'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { lotKeys, productionKeys } from '../constants'
import type { LabelUse } from '../types'
import { useProductionApi } from './useProductionApi'

export type LabelReturnResult = { ok: true; use: LabelUse } | { ok: false; error: ApiError }

/** The readings of a whole lot have no portion quantity: the return names what is left. */
function isWholeLotUse(use: LabelUse): boolean {
  return use.portion_label === 'Lote inteiro'
}

export function useLabelReturn() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ use, password, justification }: { use: LabelUse; password?: string; justification?: string }) =>
      api.returnLabelUse(use.id, {
        ...(isWholeLotUse(use) ? { quantity: use.remaining_quantity } : {}),
        ...(password ? { password } : {}),
        ...(justification ? { justification } : {}),
      }),
  })

  async function returnUse(use: LabelUse, auth: { password?: string; justification?: string } = {}): Promise<LabelReturnResult> {
    try {
      const returned = await mutation.mutateAsync({ use, ...auth })
      return { ok: true, use: returned }
    } catch (error) {
      return { ok: false, error: toApiError(error) }
    } finally {
      // Success or refusal (someone else returned it first), the order and the lot change
      void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
      void queryClient.invalidateQueries({ queryKey: key(lotKeys.all) })
    }
  }

  return { returnUse, isPending: mutation.isPending }
}

/** Where a refused return shows: the wrong password under its field, the rest in the dialog. */
export function returnFeedback(error: ApiError): { password: string | null; alert: string | null } {
  if (error.code === 'INVALID_PASSWORD') return { password: 'Senha incorreta.', alert: null }
  return { password: null, alert: error.message }
}
