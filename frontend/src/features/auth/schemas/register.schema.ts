// Registration form. Mirrors the backend rules (Spec 03 §8, parity table in
// Spec 11 §5): never stricter than the backend, which stays the source of truth.
import { z } from 'zod'

import { isValidCnpj, normalizeCnpj } from '@/shared/utils/cnpj'
import { isValidPhone, normalizePhone } from '@/shared/utils/phone'

import { newPasswordSchema } from './password.schema'

export { PASSWORD_MAX, PASSWORD_MIN } from './password.schema'

// abort on the "required" checks: an empty field shows only "Informe...",
// not the format error as well
export const registerFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(3, 'Informe seu nome completo.')
    .max(150, 'O nome pode ter no máximo 150 caracteres.'),
  email: z
    .string()
    .trim()
    .min(1, { message: 'Informe seu e-mail.', abort: true })
    .max(255, 'O e-mail pode ter no máximo 255 caracteres.')
    // unicodeEmail: the default z.email() refuses accented addresses the backend accepts
    .pipe(z.email({ pattern: z.regexes.unicodeEmail, error: 'Informe um e-mail válido.' })),
  phone: z
    .string()
    .min(1, { message: 'Informe o telefone do responsável.', abort: true })
    .refine((v) => isValidPhone(normalizePhone(v)), 'Telefone inválido. Informe DDD e número.'),
  password: newPasswordSchema,
  // The company block starts at the CNPJ: its lookup fills the names (Auth 22)
  cnpj: z
    .string()
    .min(1, { message: 'Informe o CNPJ.', abort: true })
    .refine((v) => isValidCnpj(normalizeCnpj(v)), 'CNPJ inválido.'),
  corporateName: z
    .string()
    .trim()
    .min(2, 'Informe a razão social.')
    .max(200, 'A razão social pode ter no máximo 200 caracteres.'),
  // Optional: without it the app shows the corporate name (Auth 18 D3)
  tradeName: z
    .string()
    .trim()
    .max(150, 'O nome fantasia pode ter no máximo 150 caracteres.')
    .refine((v) => v === '' || v.length >= 2, 'O nome fantasia precisa ter pelo menos 2 caracteres.'),
  acceptTerms: z
    .boolean()
    .refine((v) => v, 'Para continuar, aceite os Termos de uso e a Política de privacidade.'),
})

export type RegisterFormValues = z.infer<typeof registerFormSchema>

export const registerFormDefaults: RegisterFormValues = {
  name: '',
  email: '',
  phone: '',
  password: '',
  cnpj: '',
  corporateName: '',
  tradeName: '',
  acceptTerms: false,
}
