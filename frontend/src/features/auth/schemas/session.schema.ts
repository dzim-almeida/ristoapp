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
})

export const authResponseSchema = z.object({
  access_token: z.string().min(1),
  token_type: z.literal('bearer'),
  user: authUserSchema,
  company: authCompanySchema,
})
