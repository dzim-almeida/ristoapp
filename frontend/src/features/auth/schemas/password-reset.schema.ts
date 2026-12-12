// Password recovery by e-mail code (Auth 21): API responses and the forms of the three steps.
import { z } from 'zod'

import { RESET_CODE_LENGTH } from '../constants'
import { loginFormSchema } from './login.schema'
import { confirmPasswordSchema, newPasswordSchema, passwordsMatch } from './password.schema'

// --- API responses (Auth 19 §4) -----------------------------------------------------------

export const resetRequestedSchema = z.object({
  // The backend sends 900; anything absurd is outside the contract
  expires_in: z.number().int().positive().max(3600),
})

export const resetStepSchema = z.object({
  challenge_token: z.string().min(1).max(2048),
  expires_in: z.number().int().positive().max(3600),
})

export const resetDoneSchema = z.object({
  email: z.string().min(1),
})

// --- Forms ---------------------------------------------------------------------------------

/** Step 1. Same e-mail rule as the login: the backend decides the rest. */
export const resetEmailFormSchema = z.object({
  email: loginFormSchema.shape.email,
})

const CODE_SHAPE = new RegExp(`^\\d{${RESET_CODE_LENGTH}}$`)

/** Step 2. The input keeps digits only (§8.2); the regex guards the rest. */
export const resetCodeFormSchema = z.object({
  code: z
    .string()
    .min(1, { message: 'Informe o código.', abort: true })
    .regex(CODE_SHAPE, `O código tem ${RESET_CODE_LENGTH} números.`),
})

/** Step 3. Same rule and confirmation as the other new-password forms (Auth 20 §5.1). */
export const resetPasswordFormSchema = z
  .object({
    newPassword: newPasswordSchema,
    confirmPassword: confirmPasswordSchema,
  })
  .refine(...passwordsMatch)

export type ResetEmailFormValues = z.infer<typeof resetEmailFormSchema>
export type ResetCodeFormValues = z.infer<typeof resetCodeFormSchema>
export type ResetPasswordFormValues = z.infer<typeof resetPasswordFormSchema>
