import { deviceHttp } from '@/shared/api/device'
import { successEnvelope } from '@/shared/api/envelope'

import { currentDeviceSchema, pairedDeviceSchema } from './schemas/pair.schema'

const currentEnvelope = successEnvelope(currentDeviceSchema)
const pairedEnvelope = successEnvelope(pairedDeviceSchema)

/** Calls of the device itself, through the device client: the cookie, never the user session. */
export const deviceService = {
  async getDevice() {
    const { data } = await deviceHttp.get<unknown>('/device')
    return currentEnvelope.parse(data).data
  },

  /** The token comes back only in the HttpOnly cookie (decision 38). */
  async pair(code: string) {
    const { data } = await deviceHttp.post<unknown>('/pair', { code })
    return pairedEnvelope.parse(data).data.device
  },
}
