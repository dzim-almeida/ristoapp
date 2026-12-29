// The cooks of the shared device selection (Operational 03), shared by every feature that asks for
// the PIN on the device (Operational 10 D2): production, inventory and movements.
import { z } from 'zod'

import { deviceHttp } from './device'
import { successEnvelope } from './envelope'

/** A cook of the device selection (GET /operational/operators). */
export const operatorSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
})

/** A cook of the device selection, in the LIFO order of the device. */
export type Operator = z.infer<typeof operatorSchema>

/** Who does a write on the device: the declared cook, plus the PIN on a protected action. */
export interface OperatorIdentity {
  operator_id: string
  pin?: string
}

const operatorsEnvelope = successEnvelope(operatorSchema.array())

/** The calls of the cooks, as an object: tests replace a method with vi.spyOn. */
export const operatorsService = {
  /** Cooks with a PIN, in the LIFO order of this device (operational decision 44). */
  async listOperators(): Promise<Operator[]> {
    const { data } = await deviceHttp.get<unknown>('/operators')
    return operatorsEnvelope.parse(data).data
  },
}
