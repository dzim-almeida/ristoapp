import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import ForbiddenView from './ForbiddenView.vue'

describe('ForbiddenView', () => {
  it('explains the denial and goes back home', async () => {
    // case 25
    const stub = { render: () => null }
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', name: 'painel', component: stub },
        { path: '/login', name: 'login', component: stub },
        { path: '/acesso-negado', name: 'forbidden', component: ForbiddenView },
      ],
    })
    await router.push('/acesso-negado')
    const wrapper = mount(ForbiddenView, { global: { plugins: [router] } })

    expect(wrapper.get('h1').text()).toBe('Acesso negado')
    expect(wrapper.text()).toContain(
      'Seu perfil não tem permissão para acessar esta página. Se precisar desse acesso, fale com o administrador do restaurante.',
    )

    await wrapper.get('main button').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('painel')
  })
})
