// Response and form schemas of the device administration (Operational 06 §5)
import { z } from 'zod'

export const DEVICE_NAME_MAX_LENGTH = 60

export const deviceStatusSchema = z.enum(['pending', 'active', 'revoked'])

export const deviceSchema = z.object({
  id: z.string().uuid(),
  name: z.string(),
  status: deviceStatusSchema,
  paired_at: z.string().nullable(),
  last_seen_at: z.string().nullable(),
  revoked_at: z.string().nullable(),
})

export const pairingCodeSchema = z.object({ code: z.string(), expires_at: z.string() })

export const deviceCreatedSchema = z.object({ device: deviceSchema, pairing_code: pairingCodeSchema })

export const securityAlertSchema = z.object({
  type: z.enum(['device_blocked', 'operator_blocked']),
  device_name: z.string(),
  operator_name: z.string().nullable(),
  locked_until: z.string(),
  created_at: z.string(),
})

export const deviceCreateFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Informe o nome do dispositivo.')
    .max(DEVICE_NAME_MAX_LENGTH, `Use até ${DEVICE_NAME_MAX_LENGTH} caracteres.`),
})

export type DeviceCreateFormValues = z.input<typeof deviceCreateFormSchema>
