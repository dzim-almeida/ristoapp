// Responses of the team API (Team 01 §4). Lenient where the screen decides nothing
// (the e-mail), strict where it does (role and status drive badges and menus).
import { z } from 'zod'

// The same values as the auth roleSchema: a feature does not import another one's
// schemas (frontend rule §3); the test compares them with the auth Role type
export const memberRoleSchema = z.enum(['admin', 'stockist', 'cook'])
export const memberStatusSchema = z.enum(['active', 'pending', 'inactive'])

export const teamMemberSchema = z.object({
  id: z.uuid(),
  user_id: z.uuid(),
  name: z.string().min(1),
  email: z.string().min(1),
  phone: z.string().regex(/^\d{10,11}$/).nullable(),
  role: memberRoleSchema,
  status: memberStatusSchema,
  joined_at: z.iso.datetime({ offset: true }),
})

export const teamSummarySchema = z.object({
  total: z.number().int().nonnegative(),
  admin: z.number().int().nonnegative(),
  stockist: z.number().int().nonnegative(),
  cook: z.number().int().nonnegative(),
})
