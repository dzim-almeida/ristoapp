// Form of the first-access password change (Spec 15 §5.3).
import { z } from 'zod'

import { newPasswordSchema } from './password.schema'

export const changePasswordFormSchema = z
  .object({
    newPassword: newPasswordSchema,
    // A confirmation here, unlike the registration: a mistyped new password costs a
    // new temporary password from the admin (Spec 15 D4)
    confirmPassword: z.string().min(1, 'Repita a nova senha.'),
    acceptTerms: z
      .boolean()
      .refine((v) => v, 'Para continuar, aceite os Termos de uso e a Política de privacidade.'),
  })
  // Compared only once the confirmation is filled: never "do not match" next to "Repita..."
  .refine((v) => v.confirmPassword.length === 0 || v.confirmPassword === v.newPassword, {
    path: ['confirmPassword'],
    message: 'As senhas não conferem.',
  })

export type ChangePasswordFormValues = z.infer<typeof changePasswordFormSchema>

export const changePasswordFormDefaults: ChangePasswordFormValues = {
  newPassword: '',
  confirmPassword: '',
  acceptTerms: false,
}
