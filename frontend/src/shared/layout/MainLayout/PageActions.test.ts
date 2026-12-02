import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h, provide, ref } from 'vue'

import { PAGE_ACTIONS_TARGET } from './navigation'
import PageActions from './PageActions.vue'

const action = () => h('button', 'Adicionar Membro')

afterEach(() => {
  document.body.innerHTML = ''
})

describe('PageActions', () => {
  it('renders the actions in place without a target', () => {
    const wrapper = mount(defineComponent({ render: () => h('div', [h(PageActions, null, { default: action })]) }), {
      attachTo: document.body,
    })

    expect(wrapper.find('button').text()).toBe('Adicionar Membro')
  })

  it('moves the actions to the place the layout gives', async () => {
    const Layout = defineComponent({
      setup() {
        provide(PAGE_ACTIONS_TARGET, ref('#acoes'))
        return () => [h('div', { id: 'acoes' }), h('main', [h(PageActions, null, { default: action })])]
      },
    })
    mount(Layout, { attachTo: document.body })

    expect(document.querySelector('#acoes button')?.textContent).toBe('Adicionar Membro')
    expect(document.querySelector('main button')).toBeNull()
  })
})
