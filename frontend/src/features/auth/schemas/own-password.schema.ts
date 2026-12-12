// Form of the signed-in password change (Auth 20 §5.2).
import { z } from 'zod'

import { PASSWORD_MAX_LENGTH } from '../constants'
import { confirmPasswordSchema, newPasswordSchema, passwordsMatch } from './password.schema'

export const ownPasswordFormSchema = z
  .object({
    // Only compared by the backend: an old password may break today's rule (as in the login)
    currentPassword: z
      .string()
      .min(1, 'Informe sua senha atual.')
      .max(PASSWORD_MAX_LENGTH, `A senha pode ter no máximo ${PASSWORD_MAX_LENGTH} caracteres.`),
    newPassword: newPasswordSchema,
    confirmPassword: confirmPasswordSchema,
  })
  .refine(...passwordsMatch)
  // Caught here to spare a request; the backend checks it too (PASSWORD_REUSED)
  .refine((v) => v.currentPassword.length === 0 || v.newPassword !== v.currentPassword, {
    path: ['newPassword'],
    message: 'A nova senha precisa ser diferente da senha atual.',
  })

export type OwnPasswordFormValues = z.infer<typeof ownPasswordFormSchema>

export const ownPasswordFormDefaults: OwnPasswordFormValues = {
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
}
