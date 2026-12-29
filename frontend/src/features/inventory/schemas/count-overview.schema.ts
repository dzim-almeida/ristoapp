// Only what the stock reads of the count overview (Stock-Count 18, R19; Inventory 32 §8.2):
// features declare their own schemas.
import { z } from 'zod'

export const countOverviewSchema = z.object({ last_complete_count_at: z.string().nullable() })
