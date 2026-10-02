// "Editar dados" form (Team 04 §7.3): the same rules as the registration (Spec 11 §5);
// the phone is optional, as in the backend (Team 03 §4.2).
import { z } from 'zod'

import { isValidPhone, normalizePhone } from '@/shared/utils/phone'

export const memberProfileFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(3, 'Informe o nome completo.')
    .max(150, 'O nome pode ter no máximo 150 caracteres.'),
  phone: z
    .string()
    .refine((v) => v.trim() === '' || isValidPhone(normalizePhone(v)), 'Telefone inválido. Informe DDD e número.'),
})

export type MemberProfileFormValues = z.infer<typeof memberProfileFormSchema>
