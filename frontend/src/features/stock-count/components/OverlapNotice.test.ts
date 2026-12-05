import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import OverlapNotice from './OverlapNotice.vue'

const overlap = (code: string, count: number, id: string) => ({ execution: { id, code }, item_count: count })

describe('OverlapNotice', () => {
  it('writes one line per open execution, and nothing without one', () => {
    // Stock-Count 10 · case 24
    const one = mount(OverlapNotice, { props: { overlaps: [overlap('CT-0030', 2, '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e')] } })
    expect(one.text()).toBe('2 insumos desta contagem também estão em CT-0030, que está aberta. Você pode contar normalmente.')

    const two = mount(OverlapNotice, {
      props: { overlaps: [overlap('CT-0030', 2, '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e'), overlap('CT-0029', 1, '7c8d9e0f-1a2b-4c3d-8e4f-5a6b7c8d9e0f')] },
    })
    expect(two.findAll('li').map((line) => line.text())).toEqual([
      '2 insumos desta contagem também estão em CT-0030, que está aberta. Você pode contar normalmente.',
      '1 insumo desta contagem também está em CT-0029, que está aberta. Você pode contar normalmente.',
    ])
    expect(mount(OverlapNotice, { props: { overlaps: [] } }).find('ul').exists()).toBe(false)
  })
})
