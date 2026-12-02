// Groups of Configurações (NAV-03 §3, decision 1 of the settings agreement)
import {
  Bell,
  Box,
  Building2,
  CircleAlert,
  Clock,
  FileText,
  KeyRound,
  Lock,
  MonitorSmartphone,
  Printer,
  SlidersHorizontal,
  Sun,
  Tablet,
  Users,
} from '@lucide/vue'
import type { Component } from 'vue'

import type { BadgeTone, IconTileTone } from '@/shared/components'

import type { NotificationKind } from './types'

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
  // Reads of the home page (Settings 04), under 'settings' so they never mix with the
  // caches of the features that own the routes
  home: (read: 'account' | 'sessions' | 'team' | 'devices') => [...settingsKeys.all, 'home', read] as const,
  // Notifications (Settings 06); the home page reads the same preferences
  notificationPreferences: () => [...settingsKeys.all, 'notification-preferences'] as const,
  notifications: () => [...settingsKeys.all, 'notifications'] as const,
  notificationList: (filter: string, page: number) => [...settingsKeys.notifications(), filter, page] as const,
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

// --- Home page (Settings 04 §3) ------------------------------------------------------------

/** A card of the home page; it shows only when its route exists and the role may open it. */
export interface HomeCard {
  route: string
  title: string
  description: string
  icon: Component
}

/** The cards of each group, in the Figma order (frame 1433:2031). */
export const HOME_CARDS: Record<SettingsGroup, HomeCard[]> = {
  account: [
    { route: 'senha-seguranca', title: 'Senha e Segurança', description: 'Troque sua senha e veja como recuperar o acesso.', icon: Lock },
    { route: 'sessoes-ativas', title: 'Sessões Ativas', description: 'Aparelhos conectados à sua conta.', icon: MonitorSmartphone },
    { route: 'termos-privacidade', title: 'Termos e Privacidade', description: 'Documentos e versões que você aceitou.', icon: FileText },
    { route: 'meu-pin', title: 'Meu PIN', description: 'PIN de 4 dígitos para as ações no aparelho da cozinha.', icon: KeyRound },
  ],
  preferences: [
    { route: 'aparencia', title: 'Aparência', description: 'Tema claro, escuro ou do sistema.', icon: Sun },
    { route: 'preferencias-notificacao', title: 'Notificações', description: 'Quais alertas você quer receber.', icon: Bell },
  ],
  station: [
    {
      route: 'impressora-dispositivo',
      title: 'Impressora e dispositivo',
      description: 'Etiqueta de teste e pareamento deste aparelho com a cozinha.',
      icon: Printer,
    },
  ],
  restaurant: [
    // "fuso horário" left the Figma text: the time zone is out of scope (decision 36)
    { route: 'dados-empresa', title: 'Dados da Empresa', description: 'Razão social, contato e endereço.', icon: Building2 },
    { route: 'parametros-operacionais', title: 'Parâmetros Operacionais', description: 'Metas de CMV, markup e alertas de validade.', icon: SlidersHorizontal },
    { route: 'equipe', title: 'Equipe', description: 'Funcionários, cargos e acessos.', icon: Users },
    { route: 'dispositivos', title: 'Dispositivos operacionais', description: 'Aparelhos compartilhados da cozinha e alertas de PIN.', icon: Tablet },
  ],
}

// --- Notifications (Settings 06 §4) --------------------------------------------------------

/** One row per kind on the preferences page, in the Figma order (frame 1433:3443). */
export const NOTIFICATION_PREFERENCE_ORDER: NotificationKind[] = ['lot_expiring', 'stock_low', 'lot_expired', 'stock_critical']

/** Texts of each kind: its preference row and its badge in the center (icon and text, RN-CFG-14–20). */
export const NOTIFICATION_KINDS: Record<
  NotificationKind,
  { title: string; description: string; badge: string; icon: Component; badgeTone: BadgeTone; tileTone: IconTileTone }
> = {
  lot_expiring: {
    title: 'Lotes próximos ao vencimento',
    description: 'Lembrete de que um lote está entrando na faixa de atenção.',
    badge: 'Vence em breve',
    icon: Clock,
    badgeTone: 'amber',
    tileTone: 'amber',
  },
  stock_low: {
    title: 'Estoque abaixo do mínimo',
    description: 'Aviso quando um insumo atinge o estoque mínimo.',
    badge: 'Abaixo do mínimo',
    icon: Box,
    badgeTone: 'amber',
    tileTone: 'amber',
  },
  lot_expired: {
    title: 'Lotes vencidos',
    description: 'Fica sempre ativo para alertar sobre lotes vencidos.',
    badge: 'Vencido',
    icon: CircleAlert,
    badgeTone: 'danger',
    tileTone: 'brand',
  },
  stock_critical: {
    title: 'Estoque crítico',
    description: 'Fica sempre ativo para alertar sobre falta de insumos essenciais.',
    badge: 'Crítico',
    icon: Box,
    badgeTone: 'danger',
    tileTone: 'brand',
  },
}

export const PREFERENCE_SAVE_ERROR = 'Não foi possível salvar a preferência. Tente de novo.'
