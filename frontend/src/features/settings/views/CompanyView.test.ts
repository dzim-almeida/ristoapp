import { afterEach, describe, expect, it, vi } from 'vitest'

import { ADDRESS_INCOMPLETE } from '../schemas/company.schema'
import { settingsService } from '../service'
import type { Company } from '../types'
import CompanyView from './CompanyView.vue'
import { apiError, errors, input, mountSettingsPage, submit, type, unmountSettingsPage } from './settings-test-utils'

const COMPANY: Company = {
  corporate_name: 'La Piazza Restaurante Ltda.',
  trade_name: 'La Piazza',
  display_name: 'La Piazza',
  cnpj: '12345678000190',
  phone: '8835812525',
  address: { zip_code: '63500000', street: 'Rua Floriano Peixoto', number: '120', complement: null, district: 'Centro', city: 'Iguatu', state: 'CE' },
}

const NO_ADDRESS: Company = { ...COMPANY, address: null }

afterEach(() => {
  unmountSettingsPage()
  vi.restoreAllMocks()
})

describe('CompanyView', () => {
  it('shows the CNPJ read only and sends the whole form, a null trade name when empty', async () => {
    // Settings 05 case 5
    vi.spyOn(settingsService, 'getCompany').mockResolvedValue(COMPANY)
    const update = vi.spyOn(settingsService, 'updateCompany').mockResolvedValue({ ...COMPANY, trade_name: null })
    await mountSettingsPage(CompanyView)

    expect((input('cnpj') as HTMLInputElement).readOnly).toBe(true)
    expect((input('cnpj') as HTMLInputElement).value).toBe('12.345.678/0001-90')
    expect(document.querySelector('[data-part="support-only"]')?.textContent?.trim()).toBe('Somente suporte')

    await type('tradeName', '')
    await submit('corporateName')

    expect(update).toHaveBeenCalledWith({
      corporate_name: 'La Piazza Restaurante Ltda.',
      trade_name: null,
      phone: '8835812525',
      address: { zip_code: '63500000', street: 'Rua Floriano Peixoto', number: '120', complement: null, district: 'Centro', city: 'Iguatu', state: 'CE' },
      reason: null,
    })
    expect(document.querySelector('[role="status"]')?.textContent).toContain('Dados atualizados com sucesso.')
  })

  it('blocks an address filled by half on the first empty field', async () => {
    // Settings 05 case 6
    vi.spyOn(settingsService, 'getCompany').mockResolvedValue(NO_ADDRESS)
    const update = vi.spyOn(settingsService, 'updateCompany')
    await mountSettingsPage(CompanyView)

    await type('zipCode', '63500000')
    await type('street', 'Rua Floriano Peixoto')
    await submit('corporateName')

    expect(update).not.toHaveBeenCalled()
    expect(errors()).toEqual([ADDRESS_INCOMPLETE])
    expect(document.activeElement).toBe(input('number'))
  })

  it('sends address null when every address field is empty', async () => {
    // Settings 05 case 6
    vi.spyOn(settingsService, 'getCompany').mockResolvedValue(NO_ADDRESS)
    const update = vi.spyOn(settingsService, 'updateCompany').mockResolvedValue(NO_ADDRESS)
    await mountSettingsPage(CompanyView)

    await type('reason', 'Atualização do telefone')
    await submit('corporateName')

    expect(update.mock.calls[0]![0]).toMatchObject({ address: null, reason: 'Atualização do telefone' })
  })

  it('shows a 422 on address.zip_code on the CEP field', async () => {
    // Settings 05 case 7
    vi.spyOn(settingsService, 'getCompany').mockResolvedValue(COMPANY)
    vi.spyOn(settingsService, 'updateCompany').mockRejectedValue(
      apiError(422, 'VALIDATION_ERROR', 'Verifique os campos destacados.', [{ field: 'address.zip_code', message: 'CEP inválido.' }]),
    )
    await mountSettingsPage(CompanyView)

    await submit('corporateName')

    expect(errors()).toEqual(['CEP inválido.'])
    expect(document.activeElement).toBe(input('zipCode'))
  })
})
