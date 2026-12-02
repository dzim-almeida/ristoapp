import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import type { Role } from '@/features/auth/types'

import { LAST_PRINT_TEST_KEY } from '../constants'
import { settingsService } from '../service'
import { useSettingsStatuses } from './useSettingsStatuses'

const NOW = new Date(2026, 11, 2, 15, 0)

const ACCOUNT = {
  name: 'Carlos André',
  email: 'carlos@ristoapp.com.br',
  role: 'admin' as const,
  company: { display_name: 'La Piazza' },
  terms: { version: '2026-09', accepted_at: new Date(2026, 8, 15, 14, 0).toISOString() },
}

function mockReads() {
  vi.spyOn(settingsService, 'getHomeAccount').mockResolvedValue(ACCOUNT)
  vi.spyOn(settingsService, 'listHomeSessions').mockResolvedValue([{ id: 'a' }, { id: 'b' }, { id: 'c' }])
  vi.spyOn(settingsService, 'getNotificationPreferences').mockResolvedValue([
    { kind: 'stock_critical', enabled: true, mandatory: true },
    { kind: 'lot_expired', enabled: true, mandatory: true },
    { kind: 'stock_low', enabled: true, mandatory: false },
    { kind: 'lot_expiring', enabled: false, mandatory: false },
  ])
  vi.spyOn(settingsService, 'getCompany').mockResolvedValue({
    corporate_name: 'La Piazza Ltda.',
    trade_name: 'La Piazza',
    display_name: 'La Piazza',
    cnpj: '12345678000190',
    phone: null,
    address: { zip_code: '63500000', street: 'Rua A', number: '1', complement: null, district: 'Centro', city: 'Iguatu', state: 'CE' },
  })
  vi.spyOn(settingsService, 'getParameters').mockResolvedValue({
    confirmed: true,
    effective_from: new Date(2026, 10, 20, 9, 0).toISOString(),
    cmv_profitable_below: '28.00',
    cmv_alert_above: '35.00',
    margin_critical_below: '20.00',
    margin_target_above: '40.00',
    default_markup: '2.80',
    critical_stock_percent: 50,
    expiring_soon_hours: 24,
  })
  vi.spyOn(settingsService, 'getTeamSummary').mockResolvedValue({ total: 6 })
  vi.spyOn(settingsService, 'listDevices').mockResolvedValue([{ status: 'active' }, { status: 'pending' }, { status: 'revoked' }])
}

async function setup(role: Role = 'admin') {
  let api!: ReturnType<typeof useSettingsStatuses>
  mount(
    defineComponent({
      setup() {
        api = useSettingsStatuses(ref(role), () => NOW)
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
  return api
}

beforeEach(() => {
  localStorage.clear()
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useSettingsStatuses', () => {
  it('builds the status line of every card', async () => {
    mockReads()
    localStorage.setItem(LAST_PRINT_TEST_KEY, new Date(2026, 11, 2, 8, 12).toISOString())
    const { statuses } = await setup()

    expect(statuses.value).toEqual({
      'senha-seguranca': null,
      'sessoes-ativas': { text: '3 aparelhos conectados', tone: 'ok' },
      'termos-privacidade': { text: 'Aceitos em 15/09/2026', tone: 'ok' },
      'meu-pin': null,
      aparencia: { text: 'Tema claro · escuro em breve', tone: 'ok' },
      'preferencias-notificacao': { text: '3 alertas ativos · 2 obrigatórios', tone: 'ok' },
      'impressora-dispositivo': { text: 'Último teste hoje, 08:12', tone: 'ok' },
      'dados-empresa': { text: 'La Piazza · Iguatu/CE', tone: 'ok' },
      'parametros-operacionais': { text: 'Confirmados em 20/11/2026', tone: 'ok' },
      equipe: { text: '6 colaboradores ativos', tone: 'ok' },
      dispositivos: { text: '1 ativo · 1 aguardando', tone: 'ok' },
    })
  })

  it('writes one session in the singular', async () => {
    // case 4
    mockReads()
    vi.mocked(settingsService.listHomeSessions).mockResolvedValue([{ id: 'a' }])
    const { statuses } = await setup()

    expect(statuses.value['sessoes-ativas']).toEqual({ text: '1 aparelho conectado', tone: 'ok' })
  })

  it('asks for attention while the parameters are not confirmed', async () => {
    // case 5
    mockReads()
    vi.mocked(settingsService.getParameters).mockResolvedValue({ ...(await settingsService.getParameters()), confirmed: false, effective_from: null })
    const { statuses } = await setup()

    expect(statuses.value['parametros-operacionais']).toEqual({ text: 'Confirmação pendente', tone: 'attention' })
  })

  it('shows only the name of a company without address', async () => {
    // case 6
    mockReads()
    vi.mocked(settingsService.getCompany).mockResolvedValue({ ...(await settingsService.getCompany()), address: null })
    const { statuses } = await setup()

    expect(statuses.value['dados-empresa']).toEqual({ text: 'La Piazza', tone: 'ok' })
  })

  it('says when there is no device', async () => {
    // case 7
    mockReads()
    vi.mocked(settingsService.listDevices).mockResolvedValue([])
    const { statuses } = await setup()

    expect(statuses.value.dispositivos).toEqual({ text: 'Nenhum aparelho cadastrado', tone: 'ok' })
  })

  it('asks for attention without a test print on this device', async () => {
    // case 8
    mockReads()
    const { statuses } = await setup()

    expect(statuses.value['impressora-dispositivo']).toEqual({ text: 'Nenhum teste neste aparelho', tone: 'attention' })
  })

  it('leaves the card without a status when its read fails', async () => {
    // case 9
    mockReads()
    vi.mocked(settingsService.getCompany).mockRejectedValue(new Error('Network Error'))
    const { statuses } = await setup()

    expect(statuses.value['dados-empresa']).toBeNull()
    expect(statuses.value.equipe).toEqual({ text: '6 colaboradores ativos', tone: 'ok' })
  })

  it('asks for attention without a terms acceptance', async () => {
    mockReads()
    vi.mocked(settingsService.getHomeAccount).mockResolvedValue({ ...ACCOUNT, terms: { version: null, accepted_at: null } })
    const { statuses } = await setup()

    expect(statuses.value['termos-privacidade']).toEqual({ text: 'Aceite não registrado', tone: 'attention' })
  })

  it('reads only what the role can open', async () => {
    // A cook reads no notification, company, parameters, team or devices
    mockReads()
    await setup('cook')

    expect(settingsService.getNotificationPreferences).not.toHaveBeenCalled()
    expect(settingsService.getCompany).not.toHaveBeenCalled()
    expect(settingsService.getParameters).not.toHaveBeenCalled()
    expect(settingsService.getTeamSummary).not.toHaveBeenCalled()
    expect(settingsService.listDevices).not.toHaveBeenCalled()
  })
})
