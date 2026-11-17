import { z } from 'zod'

/** A cook of the device selection (GET /operational/operators, Operational 03). */
export const operatorSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
})
