import { computed, readonly, ref, shallowRef, type ComputedRef, type Ref } from 'vue'

/**
 * The bridge of the declared loss dialog (Transactions 20 §6.1), as `useStockAdjustment`: `shared/`
 * only declares the contract. A screen (Estoque, Minhas movimentações) asks for the dialog and waits
 * for the answer; the dialog and the writes live in `features/movements`, which registers the host
 * that `App.vue` mounts once. No feature imports another.
 */

/** A loss to correct, as the screen that asks already has it (the API rows of each screen differ). */
export interface DeclaredLossDraft {
  id: string
  item: DeclaredLossItem
  /** As typed, fixed point ("0.500"). */
  quantity: string
  unit: string
  cause: string
  /** ISO 8601 with offset. */
  occurredAt: string
  actorName: string
  createdAt: string
  /** The code of the validated count that already explained it ("CT-0041"), or null. */
  countCode: string | null
}

/** An item the dialog starts with: the screen that asks already shows it. */
export interface DeclaredLossItem {
  id: string
  name: string
  unit: string
}

export type DeclaredLossRequest = { mode: 'declare'; item?: DeclaredLossItem } | { mode: 'edit'; loss: DeclaredLossDraft }

/** saved: the loss was declared or corrected; cancelled: closed without it; unavailable: no host. */
export type DeclaredLossResult = { status: 'saved' } | { status: 'cancelled' } | { status: 'unavailable' }

type HostResult = Exclude<DeclaredLossResult, { status: 'unavailable' }>

const hosts = ref(0)
const pending = shallowRef<DeclaredLossRequest | null>(null)
let resolvePending: ((result: DeclaredLossResult) => void) | null = null

function settle(result: DeclaredLossResult): void {
  const resolve = resolvePending
  resolvePending = null
  pending.value = null
  resolve?.(result)
}

/** True while a host is mounted (reactive): the screen only offers the dialog then. */
export function isDeclaredLossAvailable(): boolean {
  return hosts.value > 0
}

/** Opens the dialog; settles when it closes. Nothing is written by the call. */
export function requestDeclaredLoss(request: DeclaredLossRequest): Promise<DeclaredLossResult> {
  if (hosts.value === 0) return Promise.resolve({ status: 'unavailable' })
  // One dialog at a time: a request still open is cancelled
  settle({ status: 'cancelled' })
  return new Promise((resolve) => {
    resolvePending = resolve
    pending.value = request
  })
}

/** For the host only: the request to show, the answer once the dialog closes, and the way out. */
export function registerDeclaredLossHost(): {
  pending: Readonly<Ref<DeclaredLossRequest | null>>
  settle: (result: HostResult) => void
  unregister: () => void
} {
  hosts.value += 1
  let registered = true
  return {
    pending: readonly(pending) as Readonly<Ref<DeclaredLossRequest | null>>,
    settle,
    unregister: () => {
      if (!registered) return
      registered = false
      hosts.value -= 1
      if (hosts.value === 0) settle({ status: 'cancelled' })
    },
  }
}

/** For the screen that asks for the dialog: whether a host is mounted, and the request. */
export function useDeclaredLoss(): { available: ComputedRef<boolean>; request: typeof requestDeclaredLoss } {
  return { available: computed(isDeclaredLossAvailable), request: requestDeclaredLoss }
}
