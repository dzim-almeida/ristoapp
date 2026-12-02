// Responses of Minha Conta (Auth 20 and 21): the own profile and the sessions
import { z } from 'zod'

import { roleSchema } from './session.schema'

export const myAccountSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  email: z.string(),
  phone: z.string().nullable(),
  role: roleSchema,
  joined_at: z.string(),
  company: z.object({ id: z.uuid(), display_name: z.string() }),
  terms: z.object({ version: z.string().nullable(), accepted_at: z.string().nullable() }),
})

export const mySessionSchema = z.object({
  id: z.uuid(),
  device_label: z.string(),
  last_activity_at: z.string(),
  expires_at: z.string(),
  is_current: z.boolean(),
})

export const mySessionsSchema = z.array(mySessionSchema)

export const endOthersResultSchema = z.object({ ended: z.number().int().nonnegative() })
