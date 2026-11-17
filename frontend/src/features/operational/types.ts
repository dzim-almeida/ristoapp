import type { z } from 'zod'

import type { deviceSchema, deviceStatusSchema, pairingCodeSchema, securityAlertSchema } from './schemas/device.schema'

export type Device = z.infer<typeof deviceSchema>
export type DeviceStatus = z.infer<typeof deviceStatusSchema>
/** Shown once, kept only in memory of the screen (Operational 06 decision 1). */
export type PairingCode = z.infer<typeof pairingCodeSchema>
export type SecurityAlert = z.infer<typeof securityAlertSchema>

export type DeviceAction = 'new-code' | 'revoke'
