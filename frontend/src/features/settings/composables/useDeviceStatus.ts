import { readonly, ref } from 'vue'

/** The view state of the device card (Settings 05 §4.2). */
export type DeviceStatusView =
  | { state: 'loading' }
  | { state: 'paired'; name: string; status: 'active' | 'pending' | 'revoked' }
  | { state: 'not_paired' }

/**
 * TODO(settings-05): provisional marker. Reading GET /operational/device waits for the
 * coordination decision on the device client (its 401 handler would leave the page).
 * Until then the card stays in "loading"; this file is replaced before Settings 05 ends.
 */
export function useDeviceStatus() {
  return readonly(ref<DeviceStatusView>({ state: 'loading' }))
}
