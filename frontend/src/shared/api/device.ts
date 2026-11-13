// The paired device of this browser (NAV-02): its state, read by the DeviceLayout. The device
// never has a user session: its token lives only in an HttpOnly cookie (operational decision 38).
import { reactive } from 'vue'

export type DeviceStatus = 'pending' | 'active' | 'revoked'

export interface DeviceState {
  id: string | null
  name: string | null
  status: DeviceStatus | null
}

/** Filled by the device guard of the operational feature; null until it reads GET /device. */
export const deviceState: DeviceState = reactive({ id: null, name: null, status: null })

export function setDeviceState(value: { id: string; name: string; status: DeviceStatus }): void {
  Object.assign(deviceState, value)
}

export function clearDeviceState(): void {
  Object.assign(deviceState, { id: null, name: null, status: null })
}
