import { computed, readonly, ref, shallowRef, type ComputedRef, type Ref } from 'vue'

/**
 * The bridge of the stock adjustment panel (Stock-Count 14 §6.3, option A approved on 2026-11-26).
 * `shared/` only declares the contract: a feature asks for the panel and waits for the answer; the
 * panel itself (the form and the write of the movement) lives in the feature that owns it, which
 * registers a host. `App.vue` mounts that host once, so no feature imports another (frontend
 * architecture §3, as the session bridge of Spec 09 §3.1).
 */
export interface StockAdjustmentRequest {
  itemId: string
  direction: 'increase' | 'decrease'
  /** In the display unit of the item, as the URL shortcut of Transactions 19. */
  quantity: string
  reason: string
}

/** created: the movement was written; cancelled: the panel closed without it; unavailable: no host. */
export type StockAdjustmentResult = { status: 'created' } | { status: 'cancelled' } | { status: 'unavailable' }

type HostResult = Exclude<StockAdjustmentResult, { status: 'unavailable' }>

const hosts = ref(0)
const pending = shallowRef<StockAdjustmentRequest | null>(null)
let resolvePending: ((result: StockAdjustmentResult) => void) | null = null

function settle(result: StockAdjustmentResult): void {
  const resolve = resolvePending
  resolvePending = null
  pending.value = null
  resolve?.(result)
}

/** True while a host is mounted (reactive): the screen only offers the panel then. */
export function isStockAdjustmentAvailable(): boolean {
  return hosts.value > 0
}

/** Opens the panel filled with the request; settles when it closes. Nothing is written by the call. */
export function requestStockAdjustment(request: StockAdjustmentRequest): Promise<StockAdjustmentResult> {
  if (hosts.value === 0) return Promise.resolve({ status: 'unavailable' })
  // One panel at a time: a request still open is cancelled
  settle({ status: 'cancelled' })
  return new Promise((resolve) => {
    resolvePending = resolve
    pending.value = request
  })
}

/** For the host only: the request to show, the answer once the panel closes, and the way out. */
export function registerStockAdjustmentHost(): {
  pending: Readonly<Ref<StockAdjustmentRequest | null>>
  settle: (result: HostResult) => void
  unregister: () => void
} {
  hosts.value += 1
  let registered = true
  return {
    pending: readonly(pending) as Readonly<Ref<StockAdjustmentRequest | null>>,
    settle,
    unregister: () => {
      if (!registered) return
      registered = false
      hosts.value -= 1
      if (hosts.value === 0) settle({ status: 'cancelled' })
    },
  }
}

/** For the screen that asks for the panel: whether a host is mounted, and the request. */
export function useStockAdjustment(): { available: ComputedRef<boolean>; request: typeof requestStockAdjustment } {
  return { available: computed(isStockAdjustmentAvailable), request: requestStockAdjustment }
}
