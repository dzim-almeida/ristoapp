import { computed, onScopeDispose, ref, watch, type Ref } from 'vue'

import { isValidCnpj, normalizeCnpj } from '@/shared/utils/cnpj'

import { CNPJ_LOOKUP_DEBOUNCE_MS } from '../constants'
import { authService } from '../service'
import type { CnpjLookupResult, CnpjLookupStatus } from '../types'

export type CnpjLookupState = 'idle' | 'loading' | CnpjLookupStatus

/**
 * Looks up the company of the CNPJ typed on the sign-up (Auth 22 §6.2). Only helps:
 * a failure becomes "unavailable" and never blocks the sign-up (D3). A form lookup,
 * like the e-mail check of the team, so the result stays out of the vue-query cache.
 */
export function useCnpjLookup(cnpj: Ref<string>) {
  const state = ref<CnpjLookupState>('idle')
  const result = ref<CnpjLookupResult | null>(null)
  const normalized = computed(() => normalizeCnpj(cnpj.value))

  /** The last CNPJ asked and what it got: typing it back shows that again, without asking. */
  let last: { cnpj: string; state: CnpjLookupState; result: CnpjLookupResult | null } | null = null
  let timer: ReturnType<typeof setTimeout> | undefined

  async function ask(value: string): Promise<void> {
    last = { cnpj: value, state: 'loading', result: null }
    state.value = 'loading'
    let answer: { state: CnpjLookupState; result: CnpjLookupResult | null }
    try {
      const found = await authService.lookupCnpj(value)
      answer = { state: found.status, result: found }
    } catch {
      // Network error or a 5xx of the route itself: fill in by hand
      answer = { state: 'unavailable', result: null }
    }
    // An answer about a CNPJ no longer in the field is dropped
    if (last?.cnpj !== value) return
    last = { cnpj: value, ...answer }
    if (normalized.value !== value) return
    state.value = answer.state
    result.value = answer.result
  }

  watch(normalized, (value) => {
    clearTimeout(timer)
    if (last?.cnpj === value) {
      state.value = last.state
      result.value = last.result
      return
    }
    // A new CNPJ: the notice and the address of the previous one go away
    state.value = 'idle'
    result.value = null
    if (isValidCnpj(value)) timer = setTimeout(() => void ask(value), CNPJ_LOOKUP_DEBOUNCE_MS)
  })

  onScopeDispose(() => clearTimeout(timer))

  return { state, result }
}
