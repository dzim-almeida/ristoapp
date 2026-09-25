// Registration form. Mirrors the backend rules (Spec 03 §8, parity table in
// Spec 11 §5): never stricter than the backend, which stays the source of truth.
import { z } from 'zod'

import { isValidCnpj, normalizeCnpj } from '@/shared/utils/cnpj'
import { isValidPhone, normalizePhone } from '@/shared/utils/phone'

import { PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH } from '../constants'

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
  password: z
    .string()
    .min(PASSWORD_MIN_LENGTH, `A senha precisa ter pelo menos ${PASSWORD_MIN_LENGTH} caracteres.`)
    .max(PASSWORD_MAX_LENGTH, `A senha pode ter no máximo ${PASSWORD_MAX_LENGTH} caracteres.`)
    .refine((v) => v.trim().length > 0, 'A senha não pode ser composta só de espaços.'),
  tradeName: z
    .string()
    .trim()
    .min(2, 'Informe o nome fantasia do restaurante.')
    .max(150, 'O nome fantasia pode ter no máximo 150 caracteres.'),
  cnpj: z
    .string()
    .min(1, { message: 'Informe o CNPJ.', abort: true })
    .refine((v) => isValidCnpj(normalizeCnpj(v)), 'CNPJ inválido.'),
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
  tradeName: '',
  cnpj: '',
  acceptTerms: false,
}
