import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { NEVER_POSTED_STATUS, OVERDUE_STATUS, salesStatus } from '../fixtures'
import PostingReminder from './PostingReminder.vue'

describe('PostingReminder', () => {
  it('reminds an overdue posting with the date, the days and the frequency', async () => {
    // Sales 41 · case 09
    const wrapper = mount(PostingReminder, { props: { status: OVERDUE_STATUS } })

    expect(wrapper.get('[data-part="reminder-title"]').text()).toBe('Vendas lançadas até 09/11, há 10 dias')
    expect(wrapper.text()).toContain('Sua frequência é semanal. Lance o período que falta.')
    await wrapper.findAll('button').find((button) => button.text() === 'Lançar vendas')!.trigger('click')
    expect(wrapper.emitted('post')).toHaveLength(1)
  })

  it.each([
    ['daily', 'diária'],
    ['monthly', 'mensal'],
  ] as const)('names the %s frequency', (rhythm, word) => {
    const wrapper = mount(PostingReminder, { props: { status: { ...OVERDUE_STATUS, rhythm } } })

    expect(wrapper.text()).toContain(`Sua frequência é ${word}.`)
  })

  it('reminds that nothing was posted yet', () => {
    const wrapper = mount(PostingReminder, { props: { status: NEVER_POSTED_STATUS } })

    expect(wrapper.get('[data-part="reminder-title"]').text()).toBe('Nenhuma venda lançada')
    expect(wrapper.text()).toContain('Lance o primeiro período para acompanhar o faturamento.')
    expect(wrapper.findAll('button').map((button) => button.text())).toEqual(['Lançar vendas'])
  })

  it('shows nothing when the sales are up to date', () => {
    expect(mount(PostingReminder, { props: { status: salesStatus() } }).html()).toBe('<!--v-if-->')
  })
})
