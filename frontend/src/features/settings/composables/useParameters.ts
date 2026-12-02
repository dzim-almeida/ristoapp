import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { settingsKeys } from '../constants'
import type { ParametersFormValues } from '../schemas/parameters.schema'
import { settingsService } from '../service'
import type { UpdateParametersPayload } from '../types'
import { useNotice } from './useNotice'

export interface ParametersFeedback {
  alert: string | null
  fields: Partial<Record<keyof ParametersFormValues, string>>
}

const API_TO_FORM: Record<string, keyof ParametersFormValues> = {
  cmv_profitable_below: 'cmvProfitableBelow',
  cmv_alert_above: 'cmvAlertAbove',
  margin_critical_below: 'marginCriticalBelow',
  margin_target_above: 'marginTargetAbove',
  default_markup: 'defaultMarkup',
  critical_stock_percent: 'criticalStockPercent',
  expiring_soon_hours: 'expiringSoonHours',
  reason: 'reason',
}

/** Operational parameters (Settings 01): the first save confirms them (decision 26). */
export function useParameters() {
  const queryClient = useQueryClient()
  const { notice, say } = useNotice()
  const parameters = useQuery({ queryKey: settingsKeys.parameters(), queryFn: () => settingsService.getParameters() })
  const mutation = useMutation({ mutationFn: (payload: UpdateParametersPayload) => settingsService.updateParameters(payload) })

  async function save(values: ParametersFormValues): Promise<ParametersFeedback | null> {
    try {
      const saved = await mutation.mutateAsync({
        cmv_profitable_below: values.cmvProfitableBelow,
        cmv_alert_above: values.cmvAlertAbove,
        margin_critical_below: values.marginCriticalBelow,
        margin_target_above: values.marginTargetAbove,
        default_markup: values.defaultMarkup,
        critical_stock_percent: Number(values.criticalStockPercent),
        expiring_soon_hours: Number(values.expiringSoonHours),
        reason: values.reason.trim() || null,
      })
      queryClient.setQueryData(settingsKeys.parameters(), saved)
      // The history has a new version
      await queryClient.invalidateQueries({ queryKey: [...settingsKeys.all, 'history', 'parameters'] })
      say('Parâmetros salvos.')
      return null
    } catch (error) {
      const apiError = toApiError(error)
      const fields: ParametersFeedback['fields'] = {}
      for (const [apiField, message] of Object.entries(apiError.fields)) {
        const formField = API_TO_FORM[apiField]
        if (formField) fields[formField] = message
      }
      return { alert: Object.keys(fields).length > 0 ? null : apiError.message, fields }
    }
  }

  return { parameters, save, notice, pending: computed(() => mutation.isPending.value) }
}
