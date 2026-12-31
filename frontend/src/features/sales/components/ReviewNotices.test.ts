import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { createMemoryHistory, createRouter } from 'vue-router'

import { OVERLAP, preview } from '../fixtures'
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
      'Você pode lançar mesmo assim. Mas o CMV % e o consumo esperado das contagens desses dias só aparecem depois que você confirmar que são vendas diferentes ou cancelar um dos lançamentos.',
    )
    expect(wrapper.text()).not.toContain('O sistema só avisa')
    expect(wrapper.get('[data-part="reversed"]').text()).toBe('Este arquivo já foi lançado em 10/11 e cancelado em 11/11.')
  })

  const overlap = (n: number) => ({
    ...OVERLAP, posting_id: `1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e${String(n).padStart(2, '0')}`, code: `VD-2026-0${String(n).padStart(2, '0')}`,
  })

  it('lists every overlap the admin can declare, and says how many are left', async () => {
    // Sales 29 · case 08 (decision 217: he only declares what he saw)
    const wrapper = mount(ReviewNotices, {
      props: {
        preview: preview({ overlaps: [1, 2, 3, 4, 5].map(overlap), overlaps_total: 12 }),
        'onUpdate:sameSales': (value: boolean) => wrapper.setProps({ sameSales: value }),
      },
    })
    const notice = wrapper.get('[data-part="overlap"]')

    for (const n of [1, 2, 3, 4, 5]) expect(notice.text()).toContain(`VD-2026-00${n}`)
    expect(notice.text()).not.toContain('e mais')
    expect(notice.text()).toContain('Há mais 7 lançamentos nesses dias. Confirme os outros no detalhe deste lançamento.')
    const box = notice.get<HTMLInputElement>('input[type="checkbox"]')
    expect(box.element.checked).toBe(false)
    expect(notice.text()).toContain('São vendas diferentes')
    expect(notice.text()).toContain('Marque se os lançamentos acima não repetem as mesmas vendas (salão e delivery, por exemplo).')

    await box.setValue(true)
    expect(wrapper.emitted('update:sameSales')).toEqual([[true]])
  })

  it.each([
    [['2026-11-10'], '10/11 está marcado como dia sem vendas. Ao confirmar o lançamento, a marcação é desfeita.'],
    [
      ['2026-11-10', '2026-11-11', '2026-11-12'],
      '10/11, 11/11 e 12/11 estão marcados como dias sem vendas. Ao confirmar o lançamento, as marcações são desfeitas.',
    ],
  ])('warns of the marked days it will undo (%j)', (closed_days, text) => {
    // Sales 29 · case 11
    const wrapper = mount(ReviewNotices, { props: { preview: preview({ closed_days }) } })

    const notice = wrapper.get('[data-part="closed-days"]')
    expect([notice.text(), notice.attributes('role')]).toEqual([text, 'status'])
  })

  it.each([
    ['file', null],
    ['manual', { name: 'vendas-novo', query: { modo: 'manual' } }],
  ])('says a posting without value hides the CMV %% (%s)', async (_source, revenueRoute) => {
    // Sales 29 · case 11 (D3)
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/vendas/novo', name: 'vendas-novo', component: { render: () => null } }],
    })
    const noValue = { covered: '0.00', total: '0.00', percent: null }
    const wrapper = mount(ReviewNotices, {
      props: { preview: preview({ coverage: { ...preview().coverage, revenue: noValue } }), revenueRoute },
      global: { plugins: [router] },
    })

    const notice = wrapper.get('[data-part="no-value"]')
    expect(notice.text()).toContain('Este lançamento não tem valor de venda. O CMV % das contagens desses dias não vai aparecer.')
    expect(notice.find('a').exists()).toBe(revenueRoute !== null)
    if (revenueRoute) expect(notice.get('a').text()).toBe('Informar o valor')
  })
})
