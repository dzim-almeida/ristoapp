import { afterEach, describe, expect, it, vi } from 'vitest'

import { parametersFormSchema } from '../schemas/parameters.schema'
import { settingsService } from '../service'
import type { Parameters } from '../types'
import ParametersView from './ParametersView.vue'
import { apiError, errors, mountSettingsPage, submit, unmountSettingsPage } from './settings-test-utils'

const PARAMETERS: Parameters = {
  confirmed: false,
  effective_from: null,
  cmv_profitable_below: '28.00',
  cmv_alert_above: '35.00',
  margin_critical_below: '20.00',
  margin_target_above: '40.00',
  default_markup: '2.80',
  critical_stock_percent: 50,
  expiring_soon_hours: 24,
}

afterEach(() => {
  unmountSettingsPage()
  vi.restoreAllMocks()
})

describe('ParametersView', () => {
  it('asks for a confirmation until the first save, then says "Parâmetros salvos."', async () => {
    // Settings 05 case 8
    vi.spyOn(settingsService, 'getParameters').mockResolvedValue(PARAMETERS)
    const update = vi.spyOn(settingsService, 'updateParameters').mockResolvedValue({ ...PARAMETERS, confirmed: true, effective_from: '2026-12-02T12:00:00Z' })
    await mountSettingsPage(ParametersView)
    expect(document.querySelector('[data-part="confirm-notice"]')?.textContent).toContain('Confirme os parâmetros do restaurante')

    await submit('reason')

    expect(update).toHaveBeenCalledWith({
      cmv_profitable_below: '28.00',
      cmv_alert_above: '35.00',
      margin_critical_below: '20.00',
      margin_target_above: '40.00',
      default_markup: '2.80',
      critical_stock_percent: 50,
      expiring_soon_hours: 24,
      reason: null,
    })
    expect(document.querySelector('[data-part="confirm-notice"]')).toBeNull()
    expect(document.querySelector('[role="status"]')?.textContent).toContain('Parâmetros salvos.')
  })

  it('shows the range error of the API on "Alerta de CMV acima de"', async () => {
    // Settings 05 case 9 (422 INVALID_PARAMETER_RANGES)
    vi.spyOn(settingsService, 'getParameters').mockResolvedValue({ ...PARAMETERS, confirmed: true })
    vi.spyOn(settingsService, 'updateParameters').mockRejectedValue(
      apiError(422, 'INVALID_PARAMETER_RANGES', 'O alerta de CMV precisa ser maior que o limite rentável.', [], 'cmv_alert_above'),
    )
    await mountSettingsPage(ParametersView)

    await submit('reason')

    expect(errors()).toEqual(['O alerta de CMV precisa ser maior que o limite rentável.'])
    expect(document.activeElement?.getAttribute('name')).toBe('cmvAlertAbove')
  })

  it('checks the same order on the screen before sending', () => {
    // Settings 05 case 9: the form repeats the backend rule
    const result = parametersFormSchema.safeParse({
      cmvProfitableBelow: '30',
      cmvAlertAbove: '25',
      marginTargetAbove: '40',
      marginCriticalBelow: '20',
      defaultMarkup: '2.80',
      criticalStockPercent: '50',
      expiringSoonHours: '24',
      reason: '',
    })

    expect(result.success).toBe(false)
    expect(result.error!.issues.map((issue) => [issue.path.join('.'), issue.message])).toEqual([
      ['cmvAlertAbove', 'O alerta de CMV precisa ser maior que o limite rentável.'],
    ])
  })
})
