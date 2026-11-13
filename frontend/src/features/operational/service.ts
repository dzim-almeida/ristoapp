import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

import { deviceCreatedSchema, deviceSchema, pairingCodeSchema, securityAlertSchema } from './schemas/device.schema'
import type { Device, PairingCode, SecurityAlert } from './types'

// The admin routes use the user session (Operational 01 §4); the device itself uses deviceHttp
const listEnvelope = successEnvelope(deviceSchema.array())
const deviceEnvelope = successEnvelope(deviceSchema)
const createdEnvelope = successEnvelope(deviceCreatedSchema)
const codeEnvelope = successEnvelope(pairingCodeSchema)
const alertsEnvelope = successEnvelope(securityAlertSchema.array())

const deviceUrl = (deviceId: string) => `/operational/devices/${encodeURIComponent(deviceId)}`

export const operationalService = {
  async listDevices(): Promise<Device[]> {
    const { data } = await http.get<unknown>('/operational/devices')
    return listEnvelope.parse(data).data
  },

  async createDevice(name: string): Promise<{ device: Device; pairingCode: PairingCode }> {
    const { data } = await http.post<unknown>('/operational/devices', { name })
    const parsed = createdEnvelope.parse(data).data
    return { device: parsed.device, pairingCode: parsed.pairing_code }
  },

  async issuePairingCode(deviceId: string): Promise<PairingCode> {
    const { data } = await http.post<unknown>(`${deviceUrl(deviceId)}/pairing-code`)
    return codeEnvelope.parse(data).data
  },

  async revokeDevice(deviceId: string): Promise<Device> {
    const { data } = await http.post<unknown>(`${deviceUrl(deviceId)}/revoke`)
    return deviceEnvelope.parse(data).data
  },

  async listAlerts(): Promise<SecurityAlert[]> {
    const { data } = await http.get<unknown>('/operational/devices/alerts')
    return alertsEnvelope.parse(data).data
  },
}
