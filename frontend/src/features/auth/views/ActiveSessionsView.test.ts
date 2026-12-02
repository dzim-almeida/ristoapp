import { flushPromises } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { authService } from '../service'
import type { MySession } from '../types'
import ActiveSessionsView from './ActiveSessionsView.vue'
import { mountAccountPage, unmountAccountPage } from './account-test-utils'

const CURRENT: MySession = {
  id: '1b4e28ba-2fa1-41d2-883f-0016d3cca427',
  device_label: 'Chrome · Windows',
  last_activity_at: new Date().toISOString(),
  expires_at: new Date().toISOString(),
  is_current: true,
}
const TABLET: MySession = { ...CURRENT, id: '2c5f39cb-3ab2-42e3-994a-1127e4ddb538', device_label: 'Chrome · Tablet da cozinha', is_current: false }

function notFound() {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code: 'SESSION_NOT_FOUND', message: 'Sessão não encontrada.', field: null, details: [] } }
  const response = { status: 404, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

const rows = () => [...document.querySelectorAll<HTMLElement>('[data-part="session"]')]
const button = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('button')].find((b) => b.textContent?.trim() === text)

async function click(element: HTMLElement | undefined) {
  element!.click()
  await flushPromises()
}

afterEach(() => {
  unmountAccountPage()
  vi.restoreAllMocks()
})

describe('ActiveSessionsView', () => {
  it('marks the current session, without a button, and ends another after a confirmation', async () => {
    // Auth 23 case 8
    const list = vi.spyOn(authService, 'listSessions').mockResolvedValueOnce([TABLET, CURRENT]).mockResolvedValue([CURRENT])
    const end = vi.spyOn(authService, 'endSession').mockResolvedValue()
    await mountAccountPage(ActiveSessionsView)

    expect(rows()[0]!.textContent).toContain('Sessão atual')
    expect(rows()[0]!.querySelector('button')).toBeNull()

    await click(rows()[1]!.querySelector('button')!)
    const dialog = document.querySelector('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Encerrar sessão remota?')
    expect(dialog.textContent).toContain('Chrome · Tablet da cozinha')
    expect(end).not.toHaveBeenCalled()

    await click(button('Encerrar sessão'))

    expect(end).toHaveBeenCalledWith(TABLET.id)
    expect(list).toHaveBeenCalledTimes(2)
    expect(rows()).toHaveLength(1)
    expect(document.querySelector('[role="status"]')?.textContent).toContain('Sessão encerrada.')
  })

  it('disables "Encerrar todas as demais" with only the current session', async () => {
    // Auth 23 case 9
    vi.spyOn(authService, 'listSessions').mockResolvedValue([CURRENT])
    await mountAccountPage(ActiveSessionsView)

    expect(button('Encerrar todas as demais')!.disabled).toBe(true)
  })

  it('says there were no other sessions when none ended', async () => {
    // Auth 23 case 9
    vi.spyOn(authService, 'listSessions').mockResolvedValue([CURRENT, TABLET])
    vi.spyOn(authService, 'endOtherSessions').mockResolvedValue({ ended: 0 })
    await mountAccountPage(ActiveSessionsView)

    await click(button('Encerrar todas as demais'))
    expect(document.querySelector('[role="alertdialog"]')!.textContent).toContain('Encerrar todas as demais sessões?')
    await click(button('Encerrar demais sessões'))

    expect(document.querySelector('[role="status"]')?.textContent).toContain('Não havia outras sessões abertas.')
  })

  it('reloads the list without an error when the session had already ended', async () => {
    // Auth 23 case 10
    const list = vi.spyOn(authService, 'listSessions').mockResolvedValueOnce([CURRENT, TABLET]).mockResolvedValue([CURRENT])
    vi.spyOn(authService, 'endSession').mockRejectedValue(notFound())
    await mountAccountPage(ActiveSessionsView)

    await click(rows()[1]!.querySelector('button')!)
    await click(button('Encerrar sessão'))

    expect(list).toHaveBeenCalledTimes(2)
    expect(document.querySelector('[role="alert"]')).toBeNull()
    expect(rows()).toHaveLength(1)
  })
})
