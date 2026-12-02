import { useMutation } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError, type ApiError } from '@/shared/api/errors'
import { HOME_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'
import { normalizeCnpj } from '@/shared/utils/cnpj'
import { normalizePhone } from '@/shared/utils/phone'

import { REGISTER_FIELD_ORDER } from '../constants'
import type { RegisterFormValues } from '../schemas/register.schema'
import { authService } from '../service'
import { useAuthStore } from '../store'
import type { CompanyAddress, RegisterPayload } from '../types'

type FormField = keyof RegisterFormValues

/** What the form shows after a failed registration; the form only displays it. */
export interface RegisterFeedback {
  /** General message above the form (network, 5xx...); null when it is about fields. */
  alert: string | null
  fields: Partial<Record<FormField, string>>
  /** First field with an error, in screen order. */
  focus: FormField | null
  /** API error code, e.g. to offer "Fazer login" on EMAIL_ALREADY_REGISTERED. */
  code: string
  /** The API refused the address of the CNPJ lookup: the next submit goes without it (Auth 22 §7). */
  dropAddress: boolean
}

const ADDRESS_REFUSED =
  'Não foi possível usar o endereço encontrado. Você pode informá-lo depois em Configurações.'

/** API field names (snake_case) to form field names. */
const API_TO_FORM: Record<string, FormField> = {
  name: 'name',
  email: 'email',
  phone: 'phone',
  password: 'password',
  corporate_name: 'corporateName',
  trade_name: 'tradeName',
  cnpj: 'cnpj',
  accept_terms: 'acceptTerms',
}

function toPayload(values: RegisterFormValues, address: CompanyAddress | null): RegisterPayload {
  // Masks stay in the form; the API receives only the characters that matter
  return {
    name: values.name.trim(),
    email: values.email.trim(),
    phone: normalizePhone(values.phone),
    password: values.password,
    corporate_name: values.corporateName.trim(),
    trade_name: values.tradeName.trim() || null,
    cnpj: normalizeCnpj(values.cnpj),
    address,
    accept_terms: true,
  }
}

function toFeedback(error: ApiError): RegisterFeedback {
  const fields: RegisterFeedback['fields'] = {}
  for (const [apiField, message] of Object.entries(error.fields)) {
    const formField = API_TO_FORM[apiField]
    if (formField) fields[formField] = message
  }
  // The address is not a field of the form: it came from the lookup (Auth 22 D1)
  const dropAddress = Object.keys(error.fields).some((field) => field.startsWith('address.'))
  const hasFields = Object.keys(fields).length > 0
  return {
    alert: dropAddress ? ADDRESS_REFUSED : hasFields ? null : error.message,
    fields,
    focus: REGISTER_FIELD_ORDER.find((field) => fields[field]) ?? null,
    code: error.code,
    dropAddress,
  }
}

export function useRegister() {
  const auth = useAuthStore()
  const router = useRouter()

  // Same protection as the login: the password must not stay in the vue-query cache
  const mutation = useMutation({
    mutationFn: (payload: RegisterPayload) => authService.register(payload),
    gcTime: 0,
  })

  // Unlike the login, the password is always kept: no registration error is
  // "wrong password", and retyping it would only add friction.
  async function submit(values: RegisterFormValues, address: CompanyAddress | null = null): Promise<RegisterFeedback | null> {
    try {
      auth.setSession(await mutation.mutateAsync(toPayload(values, address)))
      // replace: "Back" must not reopen the filled-in form
      await router.replace({ name: HOME_ROUTE_NAME })
      return null
    } catch (error) {
      return toFeedback(toApiError(error))
    } finally {
      mutation.reset()
    }
  }

  return { submit, isPending: computed(() => mutation.isPending.value) }
}
