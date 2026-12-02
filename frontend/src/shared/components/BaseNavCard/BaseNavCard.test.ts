import { mount } from '@vue/test-utils'
import { KeyRound } from '@lucide/vue'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import BaseNavCard, { type NavCardStatus } from './BaseNavCard.vue'

const empty = { render: () => null }
const router = createRouter({
  history: createMemoryHistory(),
  routes: [
    { path: '/', name: 'inicio', component: empty },
    { path: '/configuracoes/senha', name: 'senha', component: empty },
  ],
})

function mountCard(status?: NavCardStatus | null) {
  return mount(BaseNavCard, {
    props: {
      to: { name: 'senha' },
      title: 'Senha e Segurança',
      description: 'Troque sua senha e veja como recuperar o acesso.',
      icon: KeyRound,
      status,
    },
    global: { plugins: [router] },
  })
}

describe('BaseNavCard', () => {
  it('renders a link to the route with the title, the description and the icon', () => {
    // UI 17 case 1
    const wrapper = mountCard()

    const link = wrapper.get('a')
    expect(link.attributes('href')).toBe('/configuracoes/senha')
    expect(link.text()).toContain('Senha e Segurança')
    expect(link.text()).toContain('Troque sua senha e veja como recuperar o acesso.')
    expect(wrapper.find('svg.lucide-key-round-icon, svg.lucide-key-round').exists()).toBe(true)
  })
  it('shows the status text in the tone color, with a decorative dot', () => {
    // UI 17 case 2
    const wrapper = mountCard({ text: 'Confirmação pendente', tone: 'attention' })

    const status = wrapper.get('[data-part="status"]')
    expect(status.text()).toBe('Confirmação pendente')
    const dot = status.get('span[aria-hidden="true"]')
    expect(dot.classes()).toContain('bg-strength-fair')
  })

  it('paints the dot green when the status is ok', () => {
    // UI 17 case 2
    const wrapper = mountCard({ text: 'Sessão protegida por senha', tone: 'ok' })

    expect(wrapper.get('[data-part="status"] span[aria-hidden="true"]').classes()).toContain('bg-success')
  })

  it.each([undefined, null])('has no status line without a status (%s)', (status) => {
    // UI 17 case 3
    const wrapper = mountCard(status)

    expect(wrapper.find('[data-part="status"]').exists()).toBe(false)
  })
})
