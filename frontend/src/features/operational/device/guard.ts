// Guard of the shared device (Operational 08): checks the device before any /dispositivo route.
// It never opens nor reads a user session (decision 34).
import type { RouteLocationNormalized, Router } from 'vue-router'

import { clearDeviceState, deviceState, setDeviceHandlers, setDeviceState } from '@/shared/api/device'
import { readErrorCode } from '@/shared/api/errors'

import { deviceService } from './service'

export const DEVICE_PAIR_ROUTE_NAME = 'dispositivo-parear'
export const DEVICE_REVOKED_ROUTE_NAME = 'dispositivo-desativado'

/** GET /device answers for this long without asking again on each navigation. */
export const DEVICE_CHECK_TTL_MS = 60_000

let checkedAt = 0

function isDeviceArea(to: RouteLocationNormalized): boolean {
  return to.matched.some((record) => record.meta.device)
}

function isEntryScreen(to: RouteLocationNormalized): boolean {
  return to.name === DEVICE_PAIR_ROUTE_NAME || to.name === DEVICE_REVOKED_ROUTE_NAME
}

/** Forget the checked device: the next navigation asks the server again. */
export function forgetDevice(): void {
  checkedAt = 0
  clearDeviceState()
}

/** The device answered: its state is fresh. */
export function rememberDevice(device: { id: string; name: string; status: 'pending' | 'active' | 'revoked' }): void {
  setDeviceState(device)
  checkedAt = Date.now()
}

export function installDeviceGuard(router: Router, now: () => number = Date.now): void {
  router.beforeEach(async (to) => {
    if (!isDeviceArea(to) || isEntryScreen(to)) return true
    if (deviceState.id && now() - checkedAt < DEVICE_CHECK_TTL_MS) return true
    try {
      rememberDevice(await deviceService.getDevice())
      return true
    } catch (error) {
      const code = readErrorCode((error as { response?: { data?: unknown } }).response?.data)
      if (code === 'DEVICE_REVOKED') return { name: DEVICE_REVOKED_ROUTE_NAME, replace: true }
      if (code === 'DEVICE_NOT_PAIRED') return { name: DEVICE_PAIR_ROUTE_NAME, replace: true }
      // Offline or a server error: the screen shows its own error, the device stays where it is
      return true
    }
  })

  // A 401 of the device in the middle of a screen (a revocation): its screen, at once
  setDeviceHandlers({
    onNotPaired: () => {
      forgetDevice()
      void router.replace({ name: DEVICE_PAIR_ROUTE_NAME })
    },
    onRevoked: () => {
      forgetDevice()
      void router.replace({ name: DEVICE_REVOKED_ROUTE_NAME })
    },
  })
}
