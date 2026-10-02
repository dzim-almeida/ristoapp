// "Cadastrar Novo Membro" form (Team 05 §7.1): e-mail as in the restaurant sign-up
// (Spec 11 §5), name and phone as in "Editar dados" (Team 04 §7.3).
import { z } from 'zod'

import { memberRoleSchema } from './member.schema'
import { memberProfileFormSchema } from './profile.schema'

/** The e-mail field alone: the e-mail check only asks the API about what passes it. */
export const memberEmailSchema = z
  .string()
  .trim()
  // abort: an empty e-mail shows only one message, not the format error too
  .min(1, { message: 'Informe o e-mail do colaborador.', abort: true })
  .max(255, 'O e-mail pode ter no máximo 255 caracteres.')
  // unicodeEmail: the default z.email() refuses accented addresses the backend accepts
  .pipe(z.email({ pattern: z.regexes.unicodeEmail, error: 'Informe um e-mail válido.' }))

export const addMemberFormSchema = z.object({
  email: memberEmailSchema,
  name: memberProfileFormSchema.shape.name,
  phone: memberProfileFormSchema.shape.phone,
  // No initial role: the admin chooses on purpose (Team 05 D3)
  role: memberRoleSchema.nullable().refine((value) => value !== null, 'Escolha o cargo do colaborador.'),
})

// z.input: the refine narrows the output role to non-null, but the form starts with null
export type AddMemberFormValues = z.input<typeof addMemberFormSchema>

export const addMemberFormDefaults: AddMemberFormValues = { email: '', name: '', phone: '', role: null }

// --- Notice brought to the list by history.state (Team 05 §9.1) -----------------------
// Same care as the login notice (Auth 15 §7.3): validated, interpolated, never v-html.

const teamNoticeSchema = z.object({
  teamNotice: z.string().trim().min(1).max(300).optional().catch(undefined),
})

export function readTeamNotice(state: unknown): string | null {
  const parsed = teamNoticeSchema.safeParse(state ?? {})
  return parsed.success ? (parsed.data.teamNotice ?? null) : null
}
