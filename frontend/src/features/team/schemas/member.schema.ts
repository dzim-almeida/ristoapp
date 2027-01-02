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
  // Default for the deploy window only, as in the session (Team 07 §3)
  is_owner: z.boolean().default(false),
})

export const teamSummarySchema = z.object({
  total: z.number().int().nonnegative(),
  admin: z.number().int().nonnegative(),
  stockist: z.number().int().nonnegative(),
  cook: z.number().int().nonnegative(),
})

// --- Registration and temporary password (Team 05 §6) ---------------------------------

export const emailCheckSchema = z.object({
  status: z.enum(['available', 'already_member', 'email_in_use']),
})

// The password goes through zod and nowhere else: no refine here, since a custom
// message could carry the value into the logged issues (Team 05 §6)
export const issuedPasswordSchema = z.object({
  member: teamMemberSchema,
  temporary_password: z.string().min(8).max(128),
})
