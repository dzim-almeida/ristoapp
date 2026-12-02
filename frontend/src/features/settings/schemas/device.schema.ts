// The paired device of this browser (GET /operational/device): the settings feature keeps its
// own schema, without importing the operational one (Settings 05 revision 1)
import { z } from 'zod'

export const currentDeviceSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  status: z.enum(['pending', 'active', 'revoked']),
})
