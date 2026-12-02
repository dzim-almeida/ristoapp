// Reads of the settings home page (Settings 04): each card status has its own small schema,
// so the settings feature imports nothing from auth, team or operational
import { z } from 'zod'

export const homeAccountSchema = z.object({
  name: z.string(),
  email: z.string(),
  role: z.enum(['admin', 'stockist', 'cook']),
  company: z.object({ display_name: z.string() }),
  terms: z.object({ version: z.string().nullable(), accepted_at: z.string().nullable() }),
})

export const homeSessionsSchema = z.array(z.object({ id: z.string() }))

export const homeNotificationPreferencesSchema = z.array(z.object({ kind: z.string(), enabled: z.boolean(), mandatory: z.boolean() }))

export const homeTeamSummarySchema = z.object({ total: z.number().int() })

export const homeDevicesSchema = z.array(z.object({ status: z.enum(['pending', 'active', 'revoked']) }))
