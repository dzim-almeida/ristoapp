import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseBadge } from '@/shared/components'

import type { ItemKind, MovementOrigin, MovementType } from '../types'
import MovementTypeBadge from './MovementTypeBadge.vue'

describe('MovementTypeBadge (Transactions 20 · case 05)', () => {
  it.each<[MovementType, MovementOrigin | null, ItemKind, string, string]>([
    ['purchase', null, 'raw', 'Entrada', 'success'],
    ['count_consumption', 'stock_count', 'raw', 'Consumo da contagem', 'danger'],
    ['count_consumption', 'stock_count', 'semi_prepared', 'Saída sem leitura', 'danger'],
    ['count_surplus', 'stock_count', 'raw', 'Sobra da contagem', 'info'],
    ['label_use', null, 'semi_prepared', 'Leitura de etiqueta', 'danger'],
    ['label_return', null, 'semi_prepared', 'Devolução de etiqueta', 'info'],
    ['production_use', 'production', 'raw', 'Consumo em produção', 'neutral'],
    ['production_output', 'production', 'semi_prepared', 'Entrada de produção', 'success'],
    ['waste', 'production', 'semi_prepared', 'Descarte', 'danger'],
    ['reversal', null, 'raw', 'Estorno', 'amber'],
    // History only (J03)
    ['production_use', null, 'raw', 'Saída', 'neutral'],
    ['waste', null, 'raw', 'Perda', 'neutral'],
    ['stock_adjustment', null, 'raw', 'Ajuste', 'neutral'],
    ['sale_consumption', 'sales', 'raw', 'Consumo de vendas', 'neutral'],
    ['initial_balance', null, 'raw', 'Saldo inicial', 'brand'],
  ])('labels %s (%s, %s) as %s, %s', (type, origin, kind, label, tone) => {
    const badge = mount(MovementTypeBadge, { props: { type, origin, kind } })

    expect(badge.text()).toBe(label)
    expect(badge.attributes('data-type')).toBe(type)
    expect(badge.findComponent(BaseBadge).props('tone')).toBe(tone)
  })
})
