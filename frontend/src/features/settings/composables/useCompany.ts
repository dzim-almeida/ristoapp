import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { normalizePhone } from '@/shared/utils/phone'

import { settingsKeys } from '../constants'
import { ADDRESS_REQUIRED_FIELDS, type CompanyFormValues } from '../schemas/company.schema'
import { settingsService } from '../service'
import type { CompanyAddress, UpdateCompanyPayload } from '../types'
import { useNotice } from './useNotice'

export interface CompanyFeedback {
  alert: string | null
  fields: Partial<Record<keyof CompanyFormValues, string>>
}

const API_TO_FORM: Record<string, keyof CompanyFormValues> = {
  corporate_name: 'corporateName',
  trade_name: 'tradeName',
  phone: 'phone',
  'address.zip_code': 'zipCode',
  'address.street': 'street',
  'address.number': 'number',
  'address.complement': 'complement',
  'address.district': 'district',
  'address.city': 'city',
  'address.state': 'state',
  reason: 'reason',
}

/** All the address fields empty: no address (Settings 05 §4.3). */
function toAddress(values: CompanyFormValues): CompanyAddress | null {
  const empty = ADDRESS_REQUIRED_FIELDS.every((field) => (values[field] ?? '').trim() === '') && values.complement.trim() === ''
  if (empty) return null
  return {
    zip_code: values.zipCode.replace(/\D/g, ''),
    street: values.street.trim(),
    number: values.number.trim(),
    complement: values.complement.trim() || null,
    district: values.district.trim(),
    city: values.city.trim(),
    state: values.state ?? '',
  }
}

export function toCompanyPayload(values: CompanyFormValues): UpdateCompanyPayload {
  return {
    corporate_name: values.corporateName.trim(),
    trade_name: values.tradeName.trim() || null,
    phone: normalizePhone(values.phone) || null,
    address: toAddress(values),
    reason: values.reason.trim() || null,
  }
}

/** Company data (Settings 02): the whole form, with the history of the changes (decision 35). */
export function useCompany() {
  const queryClient = useQueryClient()
  const { notice, say } = useNotice()
  const company = useQuery({ queryKey: settingsKeys.company(), queryFn: () => settingsService.getCompany() })
  const mutation = useMutation({ mutationFn: (payload: UpdateCompanyPayload) => settingsService.updateCompany(payload) })

  async function save(values: CompanyFormValues): Promise<CompanyFeedback | null> {
    try {
      const saved = await mutation.mutateAsync(toCompanyPayload(values))
      queryClient.setQueryData(settingsKeys.company(), saved)
      await queryClient.invalidateQueries({ queryKey: [...settingsKeys.all, 'history', 'company'] })
      say('Dados atualizados com sucesso.')
      return null
    } catch (error) {
      const apiError = toApiError(error)
      const fields: CompanyFeedback['fields'] = {}
      for (const [apiField, message] of Object.entries(apiError.fields)) {
        const formField = API_TO_FORM[apiField]
        if (formField) fields[formField] = message
      }
      return { alert: Object.keys(fields).length > 0 ? null : apiError.message, fields }
    }
  }

  return { company, save, notice, pending: computed(() => mutation.isPending.value) }
}
