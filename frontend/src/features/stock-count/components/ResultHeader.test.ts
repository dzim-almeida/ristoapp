import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { executionInProgress } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import ResultHeader from './ResultHeader.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('ResultHeader', () => {
  const completed = executionInProgress({
    status: 'completed',
    validated_at: '2026-11-24T13:02:00Z',
    validated_by_name: 'Carlos André',
  })
  const reversed = { ...completed, reversed_at: '2026-11-25T12:00:00Z', reversed_by_name: 'Carla Lima', reversal_reason: 'Validada com a compra errada.' }
  const header = async (props: Record<string, unknown>, withReport = true) => {
    const router = testRouter()
    if (withReport) router.addRoute({ path: '/contagem/execucoes/:executionId/relatorio', name: 'contagem-relatorio', component: { render: () => null } })
    await router.push('/contagem')
    return mount({ render: () => h(BaseTooltipProvider, () => h(ResultHeader, props as never)) }, { attachTo: document.body, global: { plugins: [router] } })
  }
  const buttons = (node: VueWrapper) => node.findAll('button').map((button) => button.text()).filter(Boolean)

  it('writes the message of each case', async () => {
    // Stock-Count 12 · case 18, Stock-Count 20 · case 5
    const message = async (props: Record<string, unknown>) => (await header(props)).get('[data-part="result-message"]').text()
    expect(await message({ execution: completed, isAdmin: true, isResponsible: false })).toBe('Validada por Carlos André em 24/11 às 10:02. O estoque foi baixado.')
    expect(await message({ execution: reversed, isAdmin: true, isResponsible: false })).toBe('Estornada por Carla Lima em 25/11 às 09:00.')
    const sent = executionInProgress({ status: 'awaiting_validation' })
    expect(await message({ execution: sent, isAdmin: false, isResponsible: true })).toBe(
      'Você enviou esta contagem. O administrador vai conferir e validar. Aqui você só consulta o resultado.',
    )
    // Stock-Count 58 · case 18: the admin finalizes (decision 204)
    expect(await message({ execution: sent, isAdmin: false, isResponsible: false })).toBe(
      'Esta contagem foi finalizada. O administrador vai conferir e validar. Aqui você só consulta o resultado.',
    )
    const stockist = await header({ execution: completed, isAdmin: false, isResponsible: true })
    expect(stockist.get('[data-part="values-notice"]').text()).toBe('Só o administrador confere e valida. Você vê o resultado em modo de leitura.')
  })

  it('shows the buttons by role and by state', async () => {
    // Stock-Count 12 · case 19, Stock-Count 20 · case 5
    const admin = await header({ execution: completed, isAdmin: true, isResponsible: false })
    expect(buttons(admin)).toEqual(['Ver relatório'])
    // Stock-Count 21 · case 12: the button opens the report
    const router = admin.vm.$router
    await admin.findAll('button').find((button) => button.text() === 'Ver relatório')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-relatorio')
    expect(admin.find('[data-part="execution-menu"]').exists()).toBe(true)

    const reversedAdmin = await header({ execution: reversed, isAdmin: true, isResponsible: false })
    expect(buttons(reversedAdmin)).toEqual(['Contagem corretiva'])
    expect(reversedAdmin.find('[data-part="execution-menu"]').exists()).toBe(false)
    expect(reversedAdmin.get('[data-part="reversed"]').text()).toBe('Estornada')

    // The report has money: admin only (Stock-Count 21 · case 12)
    const stockist = await header({ execution: completed, isAdmin: false, isResponsible: true })
    expect(buttons(stockist)).toEqual([])
    expect(stockist.find('[data-part="execution-menu"]').exists()).toBe(false)

    // Before the report route (Stock-Count 21) there is no "Ver relatório"
    expect(buttons(await header({ execution: completed, isAdmin: true, isResponsible: false }, false))).toEqual([])
  })
})
