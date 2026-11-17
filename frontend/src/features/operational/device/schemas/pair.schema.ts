// Pairing code typed on the device (Operational 08 §5)
import { z } from 'zod'

export const PAIRING_ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
export const PAIRING_CODE_LENGTH = 6

/** "k7p-2m9" becomes "K7P2M9": upper case, no spaces nor hyphens, as the server compares. */
export function normalizePairingCode(raw: string): string {
  return raw.replace(/[\s-]/g, '').toUpperCase()
}

const ALPHABET_PATTERN = new RegExp(`^[${PAIRING_ALPHABET}]{${PAIRING_CODE_LENGTH}}$`)

export const pairFormSchema = z.object({
  code: z
    .string()
    .transform(normalizePairingCode)
    .refine((code) => ALPHABET_PATTERN.test(code), 'O código tem 6 letras e números, como K7P-2M9.'),
})

export type PairFormValues = z.input<typeof pairFormSchema>

export const currentDeviceSchema = z.object({
  id: z.string().uuid(),
  name: z.string(),
  status: z.enum(['pending', 'active', 'revoked']),
})

export const pairedDeviceSchema = z.object({ device: z.object({ id: z.string().uuid(), name: z.string() }) })
