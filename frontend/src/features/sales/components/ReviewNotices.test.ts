import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { preview } from '../fixtures'
import ReviewNotices from './ReviewNotices.vue'

describe('ReviewNotices', () => {
  it('says inactive recipes and items count anyway (K02)', () => {
    // Sales 21 · case 9
    const wrapper = mount(ReviewNotices, {
      props: {
        preview: preview({
          warnings: [
            { code: 'RECIPE_INACTIVE', name: 'Pizza Quatro Queijos G' },
            { code: 'RECIPE_INACTIVE', name: 'Executivo de Tilápia' },
            { code: 'ITEM_INACTIVE', name: 'Suco de laranja 300 ml' },
          ],
        }),
      },
    })
    const inactive = wrapper.get('[data-part="inactive"]').text()

    expect(inactive).toContain(
      'Fichas inativas: 2 pratos usam ficha inativa e contam mesmo assim (Pizza Quatro Queijos G e Executivo de Tilápia). Inativar a ficha não desfaz uma venda que aconteceu.',
    )
    expect(inactive).toContain('Itens de revenda inativos contam mesmo assim: Suco de laranja 300 ml.')
    expect(wrapper.text()).not.toMatch(/baixa/)
  })

  it('warns of a repeated period with what it does to the count, and of a cancelled file', () => {
    // Sales 21 · K02 and §3.1
    const wrapper = mount(ReviewNotices, {
      props: {
        preview: preview({
          period: { start: '2026-11-08', end: '2026-11-17', days: 10 },
          overlaps: [{ posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e07', code: 'VD-2026-007', period_start: '2026-11-03', period_end: '2026-11-09', confirmed_at: '2026-11-10T12:12:00Z', created_by_name: 'Carlos André' }],
          reversed_postings: [
            { posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e05', code: 'VD-2026-005', confirmed_at: '2026-11-10T12:00:00-03:00', reversed_at: '2026-11-11T12:00:00-03:00' },
          ],
        }),
      },
    })

    expect(wrapper.get('[data-part="overlap"]').text()).toContain(
      'Lançar de novo conta esses dias duas vezes na comparação da contagem. O sistema só avisa: você decide.',
    )
    expect(wrapper.get('[data-part="reversed"]').text()).toBe('Este arquivo já foi lançado em 10/11 e cancelado em 11/11.')
  })
})
