import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'

import { settingsKeys } from '../constants'
import { settingsService } from '../service'

/** The view state of the device card (Settings 05 §4.2). */
export type DeviceStatusView =
  | { state: 'loading' }
  | { state: 'paired'; name: string; status: 'active' | 'pending' | 'revoked' }
  | { state: 'not_paired' }

/** Whether this browser is a paired kitchen device: 200 is paired, a 401 is not. */
export function useDeviceStatus() {
  const device = useQuery({
    queryKey: settingsKeys.device(),
    queryFn: () => settingsService.getCurrentDevice(),
    retry: false,
  })
  return computed<DeviceStatusView>(() => {
    if (device.isPending.value) return { state: 'loading' }
    const data = device.data.value
    // Any failure leaves the card informative: the way to pair is always offered
    return data ? { state: 'paired', name: data.name, status: data.status } : { state: 'not_paired' }
  })
}
