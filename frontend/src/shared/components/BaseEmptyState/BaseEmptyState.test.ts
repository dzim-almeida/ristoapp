import { Box } from '@lucide/vue'
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseEmptyState from './BaseEmptyState.vue'

describe('BaseEmptyState', () => {
  it('uses the heading level it is given', () => {
    // NAV-01 case 19
    const wrapper = mount(BaseEmptyState, { props: { title: 'Estoque em desenvolvimento', as: 'h1' } })

    expect(wrapper.get('h1').text()).toBe('Estoque em desenvolvimento')
  })

  it('is an h2 by default, with the description', () => {
    const wrapper = mount(BaseEmptyState, { props: { title: 'Nenhum item cadastrado', description: 'Cadastre o primeiro item.' } })

    expect(wrapper.get('h2').text()).toBe('Nenhum item cadastrado')
    expect(wrapper.text()).toContain('Cadastre o primeiro item.')
  })

  it('hides the icon and puts the actions below the text', () => {
    // NAV-01 case 20
    const wrapper = mount(BaseEmptyState, {
      props: { title: 'Estoque em desenvolvimento', description: 'Em breve.', icon: Box },
      slots: { actions: '<button type="button">Voltar ao Painel</button>' },
    })

    expect(wrapper.find('[aria-hidden="true"] svg').exists()).toBe(true)
    const html = wrapper.html()
    expect(html.indexOf('Voltar ao Painel')).toBeGreaterThan(html.indexOf('Em breve.'))
  })
})
