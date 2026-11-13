import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, nextTick } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { operationalService } from '../service'
import type { Device, SecurityAlert } from '../types'
import DevicesView from './DevicesView.vue'

const DEVICES: Device[] = [
  { id: '00000000-0000-4000-8000-000000000001', name: 'Bancada quente', status: 'active', paired_at: '2026-11-10T12:00:00Z', last_seen_at: '2026-11-13T09:30:00Z', revoked_at: null },
  { id: '00000000-0000-4000-8000-000000000002', name: 'Copa', status: 'pending', paired_at: null, last_seen_at: null, revoked_at: null },
  { id: '00000000-0000-4000-8000-000000000003', name: 'Praça', status: 'revoked', paired_at: '2026-10-01T12:00:00Z', last_seen_at: '2026-10-02T12:00:00Z', revoked_at: '2026-11-01T12:00:00Z' },
]

/** A fresh code: valid for ten minutes from now. */
const freshCode = () => ({ code: 'K7P2M9', expires_at: new Date(Date.now() + 10 * 60_000).toISOString() })

function apiError(status: number, code: string, field: string | null = null): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code, message: 'Já existe um dispositivo ativo com este nome.', field, details: [] } }
  return new AxiosError('x', 'ERR_BAD_REQUEST', config, {}, { status, data, statusText: '', headers: {}, config } as AxiosResponse)
}

let wrapper: VueWrapper | undefined

async function mountView() {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(DevicesView)) },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
}

const text = () => document.body.textContent ?? ''
const button = (label: string) => [...document.querySelectorAll('button')].find((item) => item.textContent?.trim() === label)!

async function openMenu(name: string): Promise<string[]> {
  const trigger = document.querySelector<HTMLButtonElement>(`button[aria-label="Ações para ${name}"]`)!
  trigger.focus()
  trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
  await flushPromises()
  await nextTick()
  return [...document.querySelectorAll('[role="menu"] [role^="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
}

async function typeName(value: string) {
  const input = document.querySelector<HTMLInputElement>('input[name="name"]')!
  input.value = value
  input.dispatchEvent(new Event('input'))
  input.dispatchEvent(new Event('blur'))
  await flushPromises()
}

beforeEach(() => {
  vi.spyOn(operationalService, 'listDevices').mockResolvedValue(DEVICES)
  vi.spyOn(operationalService, 'listAlerts').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
  vi.useRealTimers()
})

describe('DevicesView', () => {
  it('lists the three statuses and the last use', async () => {
    // Operational 06 · case 1
    await mountView()
    for (const label of ['Ativo', 'Aguardando pareamento', 'Revogado', 'Nunca usado']) expect(text()).toContain(label)
    expect(text()).toMatch(/13\/11\/2026/)
  })

  it('refuses an empty name without calling the API', async () => {
    // Operational 06 · case 2
    const create = vi.spyOn(operationalService, 'createDevice')
    await mountView()
    button('Cadastrar dispositivo').click()
    await flushPromises()

    button('Cadastrar').click()
    await flushPromises()

    expect(create).not.toHaveBeenCalled()
    expect(text()).toContain('Informe o nome do dispositivo.')
  })

  it('shows DEVICE_NAME_TAKEN in the name field', async () => {
    // Operational 06 · case 3
    vi.spyOn(operationalService, 'createDevice').mockRejectedValue(apiError(409, 'DEVICE_NAME_TAKEN', 'name'))
    await mountView()
    button('Cadastrar dispositivo').click()
    await flushPromises()
    await typeName('Copa')

    button('Cadastrar').click()
    await flushPromises()

    expect(text()).toContain('Já existe um dispositivo ativo com este nome.')
    expect(document.querySelector('input[name="name"]')!.getAttribute('aria-invalid')).toBe('true')
  })

  it('opens the code after a valid registration and reloads the list', async () => {
    // Operational 06 · case 4
    const create = vi.spyOn(operationalService, 'createDevice').mockResolvedValue({ device: DEVICES[1]!, pairingCode: freshCode() })
    await mountView()
    const list = vi.mocked(operationalService.listDevices)
    const before = list.mock.calls.length
    button('Cadastrar dispositivo').click()
    await flushPromises()
    await typeName('  Copa  ')

    button('Cadastrar').click()
    await flushPromises()

    expect(create).toHaveBeenCalledWith('Copa')
    expect(text()).toContain('K7P-2M9')
    expect(text()).toMatch(/Expira em (09:5\d|10:00)/)
    expect(list.mock.calls.length).toBeGreaterThan(before)
  })

  it('says the code expired and offers another one', async () => {
    // Operational 06 · case 5
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const expiresSoon = { code: 'K7P2M9', expires_at: new Date(Date.now() + 2000).toISOString() }
    vi.spyOn(operationalService, 'createDevice').mockResolvedValue({ device: DEVICES[1]!, pairingCode: expiresSoon })
    const issue = vi.spyOn(operationalService, 'issuePairingCode').mockResolvedValue(freshCode())
    await mountView()
    button('Cadastrar dispositivo').click()
    await flushPromises()
    await typeName('Copa')
    button('Cadastrar').click()
    await flushPromises()

    vi.advanceTimersByTime(3000)
    await nextTick()

    expect(text()).toContain('Código expirado')
    button('Gerar outro código').click()
    await flushPromises()
    expect(issue).toHaveBeenCalledWith(DEVICES[1]!.id)
    expect(text()).not.toContain('Código expirado')
  })

  it('offers only "Gerar novo código" to a revoked device', async () => {
    // Operational 06 · case 6
    await mountView()
    expect(await openMenu('Praça')).toEqual(['Gerar novo código'])
  })

  it('offers both actions to an active device', async () => {
    await mountView()
    expect(await openMenu('Bancada quente')).toEqual(['Gerar novo código', 'Revogar'])
  })

  it('asks before revoking and reloads the list', async () => {
    // Operational 06 · case 7
    const revoke = vi.spyOn(operationalService, 'revokeDevice').mockResolvedValue({ ...DEVICES[0]!, status: 'revoked' })
    await mountView()
    await openMenu('Bancada quente')
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Revogar'))!.click()
    await flushPromises()

    expect(text()).toContain('Revogar "Bancada quente"?')
    expect(text()).toContain('As ações já gravadas por ele ficam no histórico.')
    expect(revoke).not.toHaveBeenCalled()

    const confirm = [...document.querySelectorAll('[role="alertdialog"] button, [role="dialog"] button')].find((item) => item.textContent?.trim() === 'Revogar') as HTMLButtonElement
    confirm.click()
    await flushPromises()
    expect(revoke).toHaveBeenCalledWith(DEVICES[0]!.id)
  })

  it('warns that a new code stops the active device at once', async () => {
    await mountView()
    await openMenu('Bancada quente')
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Gerar novo código'))!.click()
    await flushPromises()
    expect(text()).toContain('O aparelho atual para de funcionar na hora')
  })

  it('shows an empty text without alerts, and both kinds with their duration', async () => {
    // Operational 06 · case 8
    await mountView()
    expect(text()).toContain('Nenhum bloqueio nos últimos 7 dias')
    wrapper!.unmount()
    document.body.innerHTML = ''

    const alerts: SecurityAlert[] = [
      { type: 'device_blocked', device_name: 'Praça', operator_name: null, created_at: '2026-11-13T10:00:00Z', locked_until: '2026-11-13T10:10:00Z' },
      { type: 'operator_blocked', device_name: 'Bancada quente', operator_name: 'Marcos Silva', created_at: '2026-11-13T09:00:00Z', locked_until: '2026-11-13T09:05:00Z' },
    ]
    vi.mocked(operationalService.listAlerts).mockResolvedValue(alerts)
    await mountView()
    expect(text()).toContain('Dispositivo "Praça" bloqueado por 10 min')
    expect(text()).toContain('Marcos Silva bloqueado por 5 min')
  })
})
