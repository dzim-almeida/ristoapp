// Forms of Minha Conta (Auth 23). The profile copies the rules of the team "Editar dados"
// (Team 04 §7.3) without importing the other feature; the password follows password.schema.
import { z } from 'zod'

import { isValidPhone, normalizePhone } from '@/shared/utils/phone'

import { newPasswordSchema } from './password.schema'

export const profileFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(3, 'Informe o nome completo.')
    .max(150, 'O nome pode ter no máximo 150 caracteres.'),
  phone: z
    .string()
    .refine((v) => v.trim() === '' || isValidPhone(normalizePhone(v)), 'Telefone inválido. Informe DDD e número.'),
})

export type ProfileFormValues = z.infer<typeof profileFormSchema>

export const changeMyPasswordFormSchema = z
  .object({
    currentPassword: z.string().min(1, 'Informe a senha atual.'),
    newPassword: newPasswordSchema,
    confirmPassword: z.string().min(1, 'Repita a nova senha.'),
  })
  // Compared only once the confirmation is filled, as in the first access (Spec 15)
  .refine((v) => v.confirmPassword.length === 0 || v.confirmPassword === v.newPassword, {
    path: ['confirmPassword'],
    message: 'As senhas não conferem.',
  })

export type ChangeMyPasswordFormValues = z.infer<typeof changeMyPasswordFormSchema>

export const changeMyPasswordFormDefaults: ChangeMyPasswordFormValues = {
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
}
