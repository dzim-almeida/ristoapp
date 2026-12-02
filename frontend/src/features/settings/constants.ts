// Groups of Configurações (NAV-03 §3, decision 1 of the settings agreement)

export type SettingsGroup = 'account' | 'preferences' | 'station' | 'restaurant'

/** Label of each group (above the page title, breadcrumb) and its order on the home page. */
export const SETTINGS_GROUPS: Record<SettingsGroup, { label: string; order: number }> = {
  account: { label: 'Minha Conta', order: 10 },
  preferences: { label: 'Preferências', order: 20 },
  station: { label: 'Estação de Trabalho', order: 30 },
  restaurant: { label: 'Restaurante', order: 40 },
}
