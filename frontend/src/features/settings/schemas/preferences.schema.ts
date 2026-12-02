// Preferences of the user (Settings 01)
import { z } from 'zod'

export const themeSchema = z.enum(['light', 'dark', 'system'])
export const preferencesSchema = z.object({ theme: themeSchema })
