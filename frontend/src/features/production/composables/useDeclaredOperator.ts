// The cook declared in a dialog of the shared device (decision 50): chosen at the opening, valid for
// every write of the dialog (all the QR reads of a separation) and forgotten when it closes.
import { inject, provide, ref, type InjectionKey, type Ref } from 'vue'

import type { OperatorIdentity } from '../types'

const DECLARED_OPERATOR: InjectionKey<Ref<string | null>> = Symbol('declared-operator')

/** The dialog keeps the declared cook; its parts write with it. */
export function provideDeclaredOperator(): Ref<string | null> {
  const operatorId = ref<string | null>(null)
  provide(DECLARED_OPERATOR, operatorId)
  return operatorId
}

/** Who writes in the dialog around, or nobody (the app). */
export function useDeclaredOperator(): () => OperatorIdentity | undefined {
  const operatorId = inject(DECLARED_OPERATOR, null)
  return () => (operatorId?.value ? { operator_id: operatorId.value } : undefined)
}
