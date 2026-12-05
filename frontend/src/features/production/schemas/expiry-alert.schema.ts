// "Validade a revisar" (Production 20 §5; Production 21 §8.3): a label read in the correction of a
// completed order expires before the lot of the order (count decision 140). Admin only.
import { z } from 'zod'

import { lotRefSchema } from './order.schema'

export const expiryAlertSchema = z.object({
  use_id: z.uuid(),
  label_item_name: z.string().min(1),
  label_lot_code: z.string().min(1),
  label_expires_at: z.string().min(1),
  /** The lot of the order: its code is the order's (decision 43). */
  lot: lotRefSchema,
  actor_name: z.string().min(1),
  created_at: z.string().min(1),
})
