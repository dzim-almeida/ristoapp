import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { NEVER_POSTED_STATUS, OVERDUE_STATUS, salesStatus } from '../fixtures'
import PostingReminder from './PostingReminder.vue'

describe('PostingReminder', () => {
  it('reminds an overdue posting with the days and the date', async () => {
    // Sales 10 · case 09
    const wrapper = mount(PostingReminder, { props: { status: OVERDUE_STATUS } })

    expect(wrapper.get('[data-part="reminder-title"]').text()).toBe('Última venda lançada há 10 dias')
    expect(wrapper.text()).toContain('As vendas estão lançadas até 09/11/2026. Até lá, o saldo do estoque pode estar desatualizado.')
    await wrapper.findAll('button').find((button) => button.text() === 'Lançar vendas')!.trigger('click')
    expect(wrapper.emitted('post')).toHaveLength(1)
  })

  it('reminds that nothing was posted yet', () => {
    // Sales 10 · case 09 (D3)
    const wrapper = mount(PostingReminder, { props: { status: NEVER_POSTED_STATUS } })

    expect(wrapper.get('[data-part="reminder-title"]').text()).toBe('Nenhuma venda lançada ainda')
    expect(wrapper.text()).toContain('O saldo do estoque não considera as vendas. Lance o primeiro período para começar.')
  })

  it('shows nothing when the sales are up to date', () => {
    // Sales 10 · case 09
    expect(mount(PostingReminder, { props: { status: salesStatus() } }).html()).toBe('<!--v-if-->')
  })
})
