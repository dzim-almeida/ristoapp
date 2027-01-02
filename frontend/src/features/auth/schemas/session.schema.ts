// Auth API responses. Lenient where the frontend decides nothing (the e-mail is
// not re-validated: the backend accepts addresses z.email() could refuse),
// strict where it does (role drives the route guards).
import { z } from 'zod'

export const roleSchema = z.enum(['admin', 'stockist', 'cook'])

export const authUserSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  email: z.string().min(1),
})

export const authCompanySchema = z.object({
  id: z.uuid(),
  trade_name: z.string().min(1),
  role: roleSchema,
  // The default covers only the deploy window (new frontend, old backend): without
  // it the refresh would fail the validation and drop every session (Team 07 §3)
  is_owner: z.boolean().default(false),
})

export const authResponseSchema = z.object({
  access_token: z.string().min(1),
  token_type: z.literal('bearer'),
  user: authUserSchema,
  company: authCompanySchema,
})

// --- Login with the password step (Spec 14 §4.1, Spec 15 §5.1) -----------------------------

export const sessionStepSchema = authResponseSchema.extend({
  next_step: z.literal('session'),
})

export const changePasswordStepSchema = z.object({
  next_step: z.literal('change_password'),
  challenge_token: z.string().min(1).max(2048),
  // The backend sends 600: an absurd value is a response outside the contract, not
  // a token "valid" for days in memory
  expires_in: z.number().int().positive().max(3600),
})

export const loginResponseSchema = z.discriminatedUnion('next_step', [
  sessionStepSchema,
  changePasswordStepSchema,
])
