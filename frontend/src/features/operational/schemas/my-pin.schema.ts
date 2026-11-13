// "Meu PIN" form and answer (Operational 07 §5)
import { z } from 'zod'

export const PIN_LENGTH = 4

export const myPinFormSchema = z
  .object({
    password: z.string().min(1, 'Informe a senha da sua conta.').max(128, 'Use até 128 caracteres.'),
    pin: z.string().regex(/^\d{4}$/, 'O PIN tem 4 números.'),
    pinConfirm: z.string(),
  })
  .refine((values) => values.pinConfirm === values.pin, { path: ['pinConfirm'], message: 'Os PINs não conferem.' })

export type MyPinFormValues = z.input<typeof myPinFormSchema>

export const pinSetSchema = z.object({ pin_set_at: z.string(), unlocked: z.boolean() })
