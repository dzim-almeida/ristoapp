import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { settingsService } from '../service'
import type { HistoryItem } from '../types'
import { mountSettingsPage, unmountSettingsPage } from '../views/settings-test-utils'
import ChangeHistoryDialog from './ChangeHistoryDialog.vue'

const CHANGE: HistoryItem = {
  id: '1b4e28ba-2fa1-41d2-883f-0016d3cca427',
  changed_at: new Date(2026, 11, 2, 14, 30).toISOString(),
  changed_by_name: 'Carlos André',
  reason: 'Reajuste de fornecedores',
  changes: [
    { field: 'cmv_alert_above', previous: '35.00', new: '33.50' },
    { field: 'default_markup', previous: '2.80', new: '3.00' },
  ],
}
const CONFIRMATION: HistoryItem = { ...CHANGE, id: '2c5f39cb-3ab2-42e3-994a-1127e4ddb538', reason: null, changes: [] }

function dialog(kind: 'parameters' | 'company') {
  return defineComponent(() => () => h(ChangeHistoryDialog, { open: true, kind, restaurant: 'La Piazza' }))
}

const rows = () => [...document.querySelectorAll('[role="dialog"] tbody tr')].map((row) => [...row.querySelectorAll('td, th')].map((cell) => cell.textContent?.trim()))

afterEach(() => {
  unmountSettingsPage()
  vi.restoreAllMocks()
})

describe('ChangeHistoryDialog', () => {
  it('lists one line per field, in Portuguese and formatted, with the reason and the confirmation', async () => {
    // Settings 05 case 10
    vi.spyOn(settingsService, 'listHistory').mockResolvedValue({ items: [CHANGE, CONFIRMATION], page: 1, totalPages: 1, totalItems: 2 })
    await mountSettingsPage(dialog('parameters'))

    const dialogElement = document.querySelector('[role="dialog"]')!
    expect(dialogElement.textContent).toContain('Histórico de auditoria')
    expect(dialogElement.textContent).toContain('Alterações registradas para La Piazza.')
    expect(rows()).toEqual([
      ['Carlos André', '02/12/2026, 14:30', 'Alerta de CMV acima de', '35,00%', '33,50%'],
      ['Carlos André', '02/12/2026, 14:30', 'Markup padrão', '2,80', '3,00'],
      ['Motivo: Reajuste de fornecedores'],
      ['Carlos André', '02/12/2026, 14:30', 'Parâmetros confirmados', '', ''],
    ])
  })

  it('fetches the next page when the page changes', async () => {
    // Settings 05 case 11
    const list = vi.spyOn(settingsService, 'listHistory').mockResolvedValue({ items: [CHANGE], page: 1, totalPages: 2, totalItems: 12 })
    await mountSettingsPage(dialog('company'))
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Histórico de alterações')
    expect(list).toHaveBeenLastCalledWith('company', 1)

    document.querySelector<HTMLButtonElement>('[role="dialog"] nav button[aria-label="Próxima página"]')!.click()
    await flushPromises()

    expect(list).toHaveBeenLastCalledWith('company', 2)
  })
})
