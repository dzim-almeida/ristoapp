import { computed, readonly, ref, shallowRef, type ComputedRef, type Ref } from 'vue'

/**
 * The bridge of the label reading dialog (Inventory 32 §12.1), as `useDeclaredLoss`: `shared/`
 * only declares the contract. A screen (Produções, Minhas movimentações) asks for the dialog and
 * waits for it to close; the dialog and the writes live in `features/inventory`, which registers
 * the host that `App.vue` mounts once. No feature imports another.
 */

/**
 * What the dialog opens on: a label by ids (the QR link, D07); a label by the lot code and the
 * portion label ("Devolver" of Minhas movimentações, Inventory 33 §5); or an order whose readings
 * go into it (Production 21 D1). Without a request, the dialog opens on the camera.
 */
export type LabelReadingRequest =
  | { lotId: string; portionNumber: number }
  | { lotCode: string; portionLabel: string }
  /** responsibleName: who opened the order, marked first in the PIN step of the device (Operational 10 §11.2). */
  | { order: { id: string; code: string; responsibleName?: string } }

/** closed: the dialog closed; changed says whether anything was written. unavailable: no host. */
export type LabelReadingResult = { status: 'closed'; changed: boolean } | { status: 'unavailable' }

export interface PendingLabelReading {
  request: LabelReadingRequest | null
}

type HostResult = Exclude<LabelReadingResult, { status: 'unavailable' }>

const hosts = ref(0)
const pending = shallowRef<PendingLabelReading | null>(null)
let resolvePending: ((result: LabelReadingResult) => void) | null = null

function settle(result: HostResult): void {
  const resolve = resolvePending
  resolvePending = null
  pending.value = null
  resolve?.(result)
}

/** True while a host is mounted (reactive): the screen only offers the dialog then. */
export function isLabelReadingAvailable(): boolean {
  return hosts.value > 0
}

/** Opens the dialog; settles when it closes. Nothing is written by the call. */
export function requestLabelReading(request?: LabelReadingRequest): Promise<LabelReadingResult> {
  if (hosts.value === 0) return Promise.resolve({ status: 'unavailable' })
  // One dialog at a time: a request still open is closed without changes
  settle({ status: 'closed', changed: false })
  return new Promise((resolve) => {
    resolvePending = resolve
    pending.value = { request: request ?? null }
  })
}

/** For the host only: the request to show, the answer once the dialog closes, and the way out. */
export function registerLabelReadingHost(): {
  pending: Readonly<Ref<PendingLabelReading | null>>
  settle: (result: HostResult) => void
  unregister: () => void
} {
  hosts.value += 1
  let registered = true
  return {
    pending: readonly(pending) as Readonly<Ref<PendingLabelReading | null>>,
    settle,
    unregister: () => {
      if (!registered) return
      registered = false
      hosts.value -= 1
      if (hosts.value === 0) settle({ status: 'closed', changed: false })
    },
  }
}

/** For the screen that asks for the dialog: whether a host is mounted, and the request. */
export function useLabelReading(): { available: ComputedRef<boolean>; request: typeof requestLabelReading } {
  return { available: computed(isLabelReadingAvailable), request: requestLabelReading }
}
