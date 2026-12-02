import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import type { Role } from '@/features/auth/types'
import type { NavCardStatus } from '@/shared/components'

import { settingsKeys } from '../constants'
import { settingsService } from '../service'
import { formatPrintTest } from '../utils'
import { readLastPrintTest } from './useLastPrintTest'

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

const ok = (text: string): NavCardStatus => ({ text, tone: 'ok' })
const attention = (text: string): NavCardStatus => ({ text, tone: 'attention' })
const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`

/**
 * The status line of each card of the home page (Settings 04 §3), keyed by the route name.
 * Each read has its own query and runs only for the roles that open that page; a read that
 * fails or is loading leaves its card without a status (§4).
 */
export function useSettingsStatuses(role: Ref<Role | null>, now: () => Date = () => new Date()) {
  const isAdmin = computed(() => role.value === 'admin')
  const notified = computed(() => role.value === 'admin' || role.value === 'stockist')

  const account = useQuery({ queryKey: settingsKeys.home('account'), queryFn: () => settingsService.getHomeAccount() })
  const sessions = useQuery({ queryKey: settingsKeys.home('sessions'), queryFn: () => settingsService.listHomeSessions() })
  const notifications = useQuery({
    queryKey: settingsKeys.notificationPreferences(),
    queryFn: () => settingsService.getNotificationPreferences(),
    enabled: notified,
  })
  // The same reads as the pages of Settings 05: one cache for both
  const company = useQuery({ queryKey: settingsKeys.company(), queryFn: () => settingsService.getCompany(), enabled: isAdmin })
  const parameters = useQuery({ queryKey: settingsKeys.parameters(), queryFn: () => settingsService.getParameters(), enabled: isAdmin })
  const team = useQuery({ queryKey: settingsKeys.home('team'), queryFn: () => settingsService.getTeamSummary(), enabled: isAdmin })
  const devices = useQuery({ queryKey: settingsKeys.home('devices'), queryFn: () => settingsService.listDevices(), enabled: isAdmin })
  const lastTest = readLastPrintTest()

  const statuses = computed<Record<string, NavCardStatus | null>>(() => {
    const me = account.data.value
    const preferences = notifications.data.value
    const companyData = company.data.value
    const params = parameters.data.value
    const deviceList = devices.data.value
    const acceptedAt = me?.terms.accepted_at ?? null

    let devicesStatus: NavCardStatus | null = null
    if (deviceList) {
      const active = deviceList.filter((device) => device.status === 'active').length
      const pending = deviceList.filter((device) => device.status === 'pending').length
      // Zeros are left out; none at all: "Nenhum aparelho cadastrado"
      const parts = [active && plural(active, 'ativo', 'ativos'), pending && `${pending} aguardando`].filter(Boolean)
      devicesStatus = ok(parts.length > 0 ? parts.join(' · ') : 'Nenhum aparelho cadastrado')
    }

    let companyStatus: NavCardStatus | null = null
    if (companyData) {
      const place = companyData.address ? ` · ${companyData.address.city}/${companyData.address.state}` : ''
      companyStatus = ok(`${companyData.display_name}${place}`)
    }

    let parametersStatus: NavCardStatus | null = null
    if (params) {
      parametersStatus =
        params.confirmed && params.effective_from
          ? ok(`Confirmados em ${DATE.format(new Date(params.effective_from))}`)
          : attention('Confirmação pendente')
    }

    return {
      'senha-seguranca': null,
      'sessoes-ativas': sessions.data.value ? ok(plural(sessions.data.value.length, 'aparelho conectado', 'aparelhos conectados')) : null,
      'termos-privacidade': me ? (acceptedAt ? ok(`Aceitos em ${DATE.format(new Date(acceptedAt))}`) : attention('Aceite não registrado')) : null,
      'meu-pin': null,
      // Fixed until the dark theme exists (decision 25)
      aparencia: ok('Tema claro · escuro em breve'),
      'preferencias-notificacao': preferences
        ? ok(
            `${plural(preferences.filter((item) => item.enabled).length, 'alerta ativo', 'alertas ativos')} · ` +
              `${plural(preferences.filter((item) => item.mandatory).length, 'obrigatório', 'obrigatórios')}`,
          )
        : null,
      'impressora-dispositivo': lastTest ? ok(`Último teste ${formatPrintTest(lastTest, now())}`) : attention('Nenhum teste neste aparelho'),
      'dados-empresa': companyStatus,
      'parametros-operacionais': parametersStatus,
      equipe: team.data.value ? ok(plural(team.data.value.total, 'colaborador ativo', 'colaboradores ativos')) : null,
      dispositivos: devicesStatus,
    }
  })

  return { account, statuses }
}
