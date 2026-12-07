import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import SectionError from './SectionError.vue'

describe('SectionError', () => {
  it('shows the texts of the frame S5 with the section name', () => {
    // Dashboard 07 §12, case 13
    const wrapper = mount(SectionError, { props: { errorTitle: 'o estoque' } })

    expect(wrapper.text()).toContain('Não foi possível carregar o estoque')
    expect(wrapper.text()).toContain('Os outros blocos continuam atualizados. Verifique a conexão e tente de novo.')
    expect(wrapper.text()).toContain('Tentar novamente')
  })

  it('emits retry once per click, and shows the loading state while retrying', async () => {
    const wrapper = mount(SectionError, { props: { errorTitle: 'x' } })
    await wrapper.find('button').trigger('click')
    expect(wrapper.emitted('retry')).toHaveLength(1)

    const loading = mount(SectionError, { props: { errorTitle: 'x', loading: true } })
    expect(loading.find('button').attributes('aria-busy') ?? loading.find('button').attributes('disabled')).toBeDefined()
  })
})
