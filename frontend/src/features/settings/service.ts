import { http } from '@/shared/api/client'
import { deviceHttp } from '@/shared/api/device'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { companySchema } from './schemas/company.schema'
import { currentDeviceSchema } from './schemas/device.schema'
import { historyItemSchema } from './schemas/history.schema'
import {
  homeAccountSchema,
  homeDevicesSchema,
  homeSessionsSchema,
  homeTeamSummarySchema,
} from './schemas/home.schema'
import { notificationPreferencesSchema, notificationSchema, readAllSchema } from './schemas/notifications.schema'
import { parametersSchema } from './schemas/parameters.schema'
import { preferencesSchema } from './schemas/preferences.schema'
import type {
  Company,
  HistoryItem,
  HistoryKind,
  HomeAccount,
  AppNotification,
  HomeDevices,
  HomeSessions,
  HomeTeamSummary,
  NotificationFilter,
  NotificationPreferences,
  NotificationPreferencesPatch,
  Page,
  Parameters,
  Preferences,
  UpdateCompanyPayload,
  UpdateParametersPayload,
} from './types'

const preferencesEnvelope = successEnvelope(preferencesSchema)
const parametersEnvelope = successEnvelope(parametersSchema)
const companyEnvelope = successEnvelope(companySchema)
const historyEnvelope = paginatedEnvelope(historyItemSchema)
const deviceEnvelope = successEnvelope(currentDeviceSchema)
const homeAccountEnvelope = successEnvelope(homeAccountSchema)
const homeSessionsEnvelope = successEnvelope(homeSessionsSchema)
const homeTeamEnvelope = successEnvelope(homeTeamSummarySchema)
const homeDevicesEnvelope = successEnvelope(homeDevicesSchema)

const notificationPreferencesEnvelope = successEnvelope(notificationPreferencesSchema)
const notificationsEnvelope = paginatedEnvelope(notificationSchema)
const notificationEnvelope = successEnvelope(notificationSchema)
const readAllEnvelope = successEnvelope(readAllSchema)

export const NOTIFICATIONS_PAGE_SIZE = 20

const HISTORY_URL: Record<HistoryKind, string> = {
  parameters: '/settings/parameters/history',
  company: '/settings/company/history',
}

export const HISTORY_PAGE_SIZE = 10

export const settingsService = {
  async getPreferences(): Promise<Preferences> {
    const { data } = await http.get<unknown>('/settings/preferences')
    return preferencesEnvelope.parse(data).data
  },

  async getParameters(): Promise<Parameters> {
    const { data } = await http.get<unknown>('/settings/parameters')
    return parametersEnvelope.parse(data).data
  },

  async updateParameters(payload: UpdateParametersPayload): Promise<Parameters> {
    const { data } = await http.patch<unknown>('/settings/parameters', payload)
    return parametersEnvelope.parse(data).data
  },

  async getCompany(): Promise<Company> {
    const { data } = await http.get<unknown>('/settings/company')
    return companyEnvelope.parse(data).data
  },

  async updateCompany(payload: UpdateCompanyPayload): Promise<Company> {
    const { data } = await http.patch<unknown>('/settings/company', payload)
    return companyEnvelope.parse(data).data
  },

  /**
   * The device paired in this browser, by its own cookie. A 401 means "not paired" and stays
   * with the caller: no pairing screen opens over the settings page (Settings 05 revision 1).
   */
  async getCurrentDevice() {
    const { data } = await deviceHttp.get<unknown>('/device', { skipDeviceHandlers: true })
    return deviceEnvelope.parse(data).data
  },

  async listHistory(kind: HistoryKind, page: number): Promise<Page<HistoryItem>> {
    const { data } = await http.get<unknown>(HISTORY_URL[kind], { params: { page, page_size: HISTORY_PAGE_SIZE } })
    const parsed = historyEnvelope.parse(data)
    return { items: parsed.data, page: parsed.meta.page, totalPages: parsed.meta.total_pages, totalItems: parsed.meta.total_items }
  },

  // --- reads of the home page (Settings 04): only what each card status needs --------------

  async getHomeAccount(): Promise<HomeAccount> {
    const { data } = await http.get<unknown>('/auth/me')
    return homeAccountEnvelope.parse(data).data
  },

  async listHomeSessions(): Promise<HomeSessions> {
    const { data } = await http.get<unknown>('/auth/sessions')
    return homeSessionsEnvelope.parse(data).data
  },

  async getTeamSummary(): Promise<HomeTeamSummary> {
    const { data } = await http.get<unknown>('/team/members/summary')
    return homeTeamEnvelope.parse(data).data
  },

  async listDevices(): Promise<HomeDevices> {
    const { data } = await http.get<unknown>('/operational/devices')
    return homeDevicesEnvelope.parse(data).data
  },

  // --- notifications (Settings 06), admin and stockist ---------------------------------------

  async getNotificationPreferences(): Promise<NotificationPreferences> {
    const { data } = await http.get<unknown>('/settings/notification-preferences')
    return notificationPreferencesEnvelope.parse(data).data
  },

  async updateNotificationPreferences(patch: NotificationPreferencesPatch): Promise<NotificationPreferences> {
    const { data } = await http.patch<unknown>('/settings/notification-preferences', patch)
    return notificationPreferencesEnvelope.parse(data).data
  },

  async listNotifications(filter: NotificationFilter, page: number): Promise<Page<AppNotification>> {
    const { data } = await http.get<unknown>('/settings/notifications', {
      params: { status: filter, page, page_size: NOTIFICATIONS_PAGE_SIZE },
    })
    const parsed = notificationsEnvelope.parse(data)
    return { items: parsed.data, page: parsed.meta.page, totalPages: parsed.meta.total_pages, totalItems: parsed.meta.total_items }
  },

  async markNotificationRead(id: string): Promise<AppNotification> {
    const { data } = await http.post<unknown>(`/settings/notifications/${encodeURIComponent(id)}/read`)
    return notificationEnvelope.parse(data).data
  },

  async markAllNotificationsRead(): Promise<number> {
    const { data } = await http.post<unknown>('/settings/notifications/read-all')
    return readAllEnvelope.parse(data).data.updated
  },
}
