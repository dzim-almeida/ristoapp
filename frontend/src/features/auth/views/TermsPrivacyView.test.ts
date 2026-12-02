import { afterEach, describe, expect, it, vi } from 'vitest'

import { authService } from '../service'
import { ACCOUNT, mountAccountPage, unmountAccountPage } from './account-test-utils'
import TermsPrivacyView from './TermsPrivacyView.vue'

const cells = () =>
  [...document.querySelectorAll('tbody tr')].map((row) => [...row.querySelectorAll('td, th')].slice(0, 3).map((cell) => cell.textContent?.trim()))

afterEach(() => {
  unmountAccountPage()
  vi.restoreAllMocks()
})

describe('TermsPrivacyView', () => {
  it('shows the same version and acceptance on both documents', async () => {
    // Auth 23 case 11
    vi.spyOn(authService, 'getMe').mockResolvedValue(ACCOUNT)
    await mountAccountPage(TermsPrivacyView)

    expect(cells()).toEqual([
      ['Termos de Uso', '2026-09', '15/09/2026, 14:02'],
      ['Política de Privacidade', '2026-09', '15/09/2026, 14:02'],
    ])
    expect(document.body.textContent).toContain('Os dois documentos foram aceitos juntos, na mesma versão.')
    expect(document.querySelector('[data-part="no-acceptance"]')).toBeNull()
  })

  it('shows dashes and a notice without an acceptance', async () => {
    // Auth 23 case 11
    vi.spyOn(authService, 'getMe').mockResolvedValue({ ...ACCOUNT, terms: { version: null, accepted_at: null } })
    await mountAccountPage(TermsPrivacyView)

    expect(cells()).toEqual([
      ['Termos de Uso', '—', '—'],
      ['Política de Privacidade', '—', '—'],
    ])
    expect(document.querySelector('[data-part="no-acceptance"]')?.textContent?.trim()).toBe('Não encontramos o registro do seu aceite.')
  })
})
