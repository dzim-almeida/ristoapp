import type { z } from 'zod'

import type { companyAddressSchema, companySchema } from './schemas/company.schema'
import type { historyItemSchema } from './schemas/history.schema'
import type {
  homeAccountSchema,
  homeDevicesSchema,
  homeSessionsSchema,
  homeTeamSummarySchema,
} from './schemas/home.schema'
import type { notificationKindSchema, notificationPreferencesSchema, notificationSchema } from './schemas/notifications.schema'
import type { parametersSchema } from './schemas/parameters.schema'
import type { preferencesSchema, themeSchema } from './schemas/preferences.schema'

export type Theme = z.infer<typeof themeSchema>
export type Preferences = z.infer<typeof preferencesSchema>
export type Parameters = z.infer<typeof parametersSchema>
export type Company = z.infer<typeof companySchema>
export type CompanyAddress = z.infer<typeof companyAddressSchema>
export type HistoryItem = z.infer<typeof historyItemSchema>

/** Which history the dialog shows (Settings 05 §4.5). */
export type HistoryKind = 'parameters' | 'company'

export interface Page<T> {
  items: T[]
  page: number
  totalPages: number
  totalItems: number
}

export interface UpdateParametersPayload {
  cmv_profitable_below: string
  cmv_alert_above: string
  margin_critical_below: string
  margin_target_above: string
  default_markup: string
  critical_stock_percent: number
  expiring_soon_hours: number
  reason: string | null
}

export interface UpdateCompanyPayload {
  corporate_name: string
  trade_name: string | null
  phone: string | null
  address: CompanyAddress | null
  reason: string | null
}

// --- Home page (Settings 04) ---------------------------------------------------------------
export type HomeAccount = z.infer<typeof homeAccountSchema>
export type HomeSessions = z.infer<typeof homeSessionsSchema>
export type HomeTeamSummary = z.infer<typeof homeTeamSummarySchema>
export type HomeDevices = z.infer<typeof homeDevicesSchema>

// --- Notifications (Settings 06) -----------------------------------------------------------
export type NotificationKind = z.infer<typeof notificationKindSchema>
export type AppNotification = z.infer<typeof notificationSchema>
export type NotificationPreferences = z.infer<typeof notificationPreferencesSchema>
/** Body of PATCH /settings/notification-preferences: the changed kind (the mandatory ones are refused). */
export type NotificationPreferencesPatch = Partial<Record<NotificationKind, boolean>>
export type { NotificationFilter } from './schemas/notifications.schema'
