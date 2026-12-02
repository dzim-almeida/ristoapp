// The paired device of this browser (NAV-02): its HTTP client and its state, read by the
// DeviceLayout. The device never has a user session: its token lives only in an HttpOnly cookie
// with Path=/api/v1/operational (operational decision 38), so this client sends no Authorization
// and a 401 here is never an expired session.
import axios, { AxiosError } from 'axios'
import { reactive } from 'vue'

import { readErrorCode } from './errors'

declare module 'axios' {
  interface AxiosRequestConfig {
    /**
     * A 401 of this request goes only to the caller: no pairing nor "desativado" screen.
     * A page of the signed-in app reading the device state (Settings 05 revision 1).
     */
    skipDeviceHandlers?: boolean
  }
}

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

// --- client --------------------------------------------------------------------------------------

export const deviceHttp = axios.create({
  baseURL: `${import.meta.env.VITE_API_BASE_URL ?? ''}/api/v1/operational`,
  // The device cookie goes cross-origin, as the refresh cookie of the app
  withCredentials: true,
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
})

export interface DeviceHandlers {
  /** No cookie or an unknown token: the device must pair. */
  onNotPaired: () => void
  /** Revoked by the admin: the "Dispositivo desativado" screen. */
  onRevoked: () => void
}

let handlers: DeviceHandlers | null = null

/** The operational feature registers what to do; main.ts is the composition point. */
export function setDeviceHandlers(value: DeviceHandlers | null): void {
  handlers = value
}

deviceHttp.interceptors.response.use(undefined, (error: AxiosError) => {
  if (error.response?.status === 401 && !error.config?.skipDeviceHandlers) {
    const code = readErrorCode(error.response.data)
    if (code === 'DEVICE_REVOKED') {
      clearDeviceState()
      handlers?.onRevoked()
    } else if (code === 'DEVICE_NOT_PAIRED') {
      clearDeviceState()
      handlers?.onNotPaired()
    }
  }
  throw error
})
