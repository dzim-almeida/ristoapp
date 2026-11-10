// A lot of a semi-prepared item, only what the "Lotes" block uses (Inventory 20 §4). The feature
// declares its own schema: features do not import each other (frontend rule §3).
import { z } from 'zod'

import { decimalTextSchema } from './common.schema'

export const lotSituationSchema = z.enum(['valid', 'expiring', 'expired', 'depleted'])

export const itemLotSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  produced_at: z.string().min(1),
  expires_at: z.string().min(1),
  status: lotSituationSchema,
  conservation_mode: z.object({ name: z.string().min(1), temperature_range: z.string() }),
  balance: decimalTextSchema,
  separated_quantity: decimalTextSchema,
})
