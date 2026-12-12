// Rule of a new password, shared by the registration, the first-access password change
// (Spec 15 §5.2), the signed-in change (Auth 20) and the reset (Auth 21). Same limits as the backend (Spec 03 §5.1).
import { z } from 'zod'

import { PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH } from '../constants'

export const PASSWORD_MIN = PASSWORD_MIN_LENGTH
export const PASSWORD_MAX = PASSWORD_MAX_LENGTH

export const newPasswordSchema = z
  .string()
  .min(PASSWORD_MIN, `A senha precisa ter pelo menos ${PASSWORD_MIN} caracteres.`)
  .max(PASSWORD_MAX, `A senha pode ter no máximo ${PASSWORD_MAX} caracteres.`)
  .refine((v) => v.trim().length > 0, 'A senha não pode ser composta só de espaços.')

/** Confirmation of a new password. Compared only once filled (Spec 15 §5.3). */
export const confirmPasswordSchema = z.string().min(1, 'Repita a nova senha.')

/** Refinement shared by every form with `newPassword` + `confirmPassword`. */
// An explicit tuple type (not `as const`): zod's refine wants a mutable `path`
export const passwordsMatch: [
  check: (v: { newPassword: string; confirmPassword: string }) => boolean,
  params: { path: string[]; message: string },
] = [
  (v) => v.confirmPassword.length === 0 || v.confirmPassword === v.newPassword,
  { path: ['confirmPassword'], message: 'As senhas não conferem.' },
]
