// Groups of Configurações (NAV-03 §3, decision 1 of the settings agreement)

export type SettingsGroup = 'account' | 'preferences' | 'station' | 'restaurant'

/** Label of each group (above the page title, breadcrumb) and its order on the home page. */
export const SETTINGS_GROUPS: Record<SettingsGroup, { label: string; order: number }> = {
  account: { label: 'Minha Conta', order: 10 },
  preferences: { label: 'Preferências', order: 20 },
  station: { label: 'Estação de Trabalho', order: 30 },
  restaurant: { label: 'Restaurante', order: 40 },
}

// --- Pages of Settings 05 ------------------------------------------------------------------

export const settingsKeys = {
  all: ['settings'] as const,
  preferences: () => [...settingsKeys.all, 'preferences'] as const,
  parameters: () => [...settingsKeys.all, 'parameters'] as const,
  company: () => [...settingsKeys.all, 'company'] as const,
  history: (kind: 'parameters' | 'company', page: number) => [...settingsKeys.all, 'history', kind, page] as const,
  device: () => [...settingsKeys.all, 'device'] as const,
}

/** When this device last opened a test print (ISO 8601): read by the home page too (Settings 04). */
export const LAST_PRINT_TEST_KEY = 'ristoapp.settings.lastPrintTest'

/** How long a success notice stays (as in the team, Team 04). */
export const SETTINGS_NOTICE_MS = 6000

export const ZIP_CODE_MASK = { mask: '#####-###' }

/** The 27 states, for the UF select. */
export const STATES = [
  'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA',
  'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO',
] as const

type FieldFormat = 'percent' | 'decimal' | 'percentInt' | 'hours' | 'zipCode' | 'phone' | 'text'

/** Names (PT-BR) and formats of the history fields (Settings 05 §4.5). */
export const HISTORY_FIELDS: Record<string, { label: string; format: FieldFormat }> = {
  cmv_profitable_below: { label: 'CMV rentável abaixo de', format: 'percent' },
  cmv_alert_above: { label: 'Alerta de CMV acima de', format: 'percent' },
  margin_target_above: { label: 'Meta de margem acima de', format: 'percent' },
  margin_critical_below: { label: 'Alerta de margem abaixo de', format: 'percent' },
  default_markup: { label: 'Markup padrão', format: 'decimal' },
  critical_stock_percent: { label: 'Estoque crítico', format: 'percentInt' },
  expiring_soon_hours: { label: 'Vence em breve', format: 'hours' },
  corporate_name: { label: 'Razão social', format: 'text' },
  trade_name: { label: 'Nome fantasia', format: 'text' },
  phone: { label: 'Telefone comercial', format: 'phone' },
  'address.zip_code': { label: 'CEP', format: 'zipCode' },
  'address.street': { label: 'Logradouro', format: 'text' },
  'address.number': { label: 'Número', format: 'text' },
  'address.complement': { label: 'Complemento', format: 'text' },
  'address.district': { label: 'Bairro', format: 'text' },
  'address.city': { label: 'Cidade', format: 'text' },
  'address.state': { label: 'UF', format: 'text' },
}
