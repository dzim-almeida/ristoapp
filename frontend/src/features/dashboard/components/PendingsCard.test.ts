import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { PURCHASES_EMPTY, PURCHASES_READY } from '../fixtures'

import PendingsCard from './PendingsCard.vue'

describe('PendingsCard', () => {
  it('shows only the pendings above zero, and the incomplete closing as a warning', () => {
    // Dashboard 12 §9, cases 3 and 4
    const wrapper = mount(PendingsCard, { props: { pendings: PURCHASES_READY.pendings } })

    expect(wrapper.text()).toContain('Insumos zerados')
    expect(wrapper.text()).toContain('Lotes vencidos')
    expect(wrapper.text()).toContain('Contagens atrasadas')
    expect(wrapper.text()).not.toContain('Contagens aguardando validação')
    expect(wrapper.text()).not.toContain('Insumos com saldo sem custo')
    expect(wrapper.text()).toContain('Ciclo sem fechamento completo: faltam 1 insumo')
  })

  it('nothing pending: "Nenhuma pendência"', () => {
    const wrapper = mount(PendingsCard, { props: { pendings: PURCHASES_EMPTY.pendings } })

    expect(wrapper.text()).toContain('Nenhuma pendência')
  })
})
