import { deviceHttp } from '@/shared/api/device'
import { successEnvelope } from '@/shared/api/envelope'

import { operatorSchema } from '../schemas/operator.schema'
import { createProductionService, type ProductionService } from '../service'
import type { Operator } from '../types'

const operatorsEnvelope = successEnvelope(operatorSchema.array())

/**
 * The production of the shared device (Production 19): the same calls as the app, through the
 * device client (the routes of Operational 03 to 05), plus the cooks of the selection.
 */
export const deviceProductionService: ProductionService & { listOperators(): Promise<Operator[]> } = {
  ...createProductionService(deviceHttp),

  // The device reads no item detail (Operational 03): the "Sem lote" tab does not show there
  async searchUnlottedItems() {
    return []
  },

  /** Cooks with a PIN, in the LIFO order of this device (decision 44). */
  async listOperators(): Promise<Operator[]> {
    const { data } = await deviceHttp.get<unknown>('/operators')
    return operatorsEnvelope.parse(data).data
  },
}
