// Company data (Settings 02): the response and the form, with the same rules as the
// sign-up (Auth 18) and an all-or-nothing address (Settings 05 §4.3)
import { z } from 'zod'

import { isValidPhone, normalizePhone } from '@/shared/utils/phone'

export const companyAddressSchema = z.object({
  zip_code: z.string(),
  street: z.string(),
  number: z.string(),
  complement: z.string().nullable(),
  district: z.string(),
  city: z.string(),
  state: z.string(),
})

export const companySchema = z.object({
  corporate_name: z.string(),
  trade_name: z.string().nullable(),
  display_name: z.string(),
  cnpj: z.string().nullable(),
  phone: z.string().nullable(),
  address: companyAddressSchema.nullable(),
})

/** The required parts of the address, in screen order: the first empty one gets the error. */
export const ADDRESS_REQUIRED_FIELDS = ['zipCode', 'street', 'number', 'district', 'city', 'state'] as const

export const ADDRESS_INCOMPLETE = 'Preencha o endereço completo ou deixe todos os campos em branco.'

export const companyFormSchema = z
  .object({
    corporateName: z.string().trim().min(2, 'Informe a razão social.').max(200, 'A razão social pode ter no máximo 200 caracteres.'),
    tradeName: z
      .string()
      .trim()
      .max(150, 'O nome fantasia pode ter no máximo 150 caracteres.')
      .refine((v) => v === '' || v.length >= 2, 'O nome fantasia precisa ter pelo menos 2 caracteres.'),
    phone: z
      .string()
      .refine((v) => v.trim() === '' || isValidPhone(normalizePhone(v)), 'Telefone inválido. Informe DDD e número.'),
    zipCode: z.string().refine((v) => v.trim() === '' || /^\d{8}$/.test(v.replace(/\D/g, '')), 'Informe o CEP com 8 dígitos.'),
    street: z.string().trim().max(150, 'O logradouro pode ter no máximo 150 caracteres.'),
    number: z.string().trim().max(20, 'O número pode ter no máximo 20 caracteres.'),
    complement: z.string().trim().max(100, 'O complemento pode ter no máximo 100 caracteres.'),
    district: z.string().trim().max(100, 'O bairro pode ter no máximo 100 caracteres.'),
    city: z.string().trim().max(100, 'A cidade pode ter no máximo 100 caracteres.'),
    state: z.string().nullable(),
    reason: z.string().max(300, 'O motivo pode ter no máximo 300 caracteres.'),
  })
  .superRefine((v, ctx) => {
    const filled = ADDRESS_REQUIRED_FIELDS.map((field) => (v[field] ?? '').trim() !== '')
    const anyFilled = filled.some(Boolean) || v.complement.trim() !== ''
    if (!anyFilled) return
    const firstEmpty = ADDRESS_REQUIRED_FIELDS.find((_, index) => !filled[index])
    if (firstEmpty) ctx.addIssue({ code: 'custom', path: [firstEmpty], message: ADDRESS_INCOMPLETE })
  })

export type CompanyFormValues = z.input<typeof companyFormSchema>
