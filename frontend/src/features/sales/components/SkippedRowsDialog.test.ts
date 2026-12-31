import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { SkippedRow } from '../types'
import SkippedRowsDialog from './SkippedRowsDialog.vue'

const row = (line: number, overrides: Partial<SkippedRow> = {}): SkippedRow => ({
  line,
  code: String(line),
  name: `Produto ${line}`,
  reason: 'INVALID_QUANTITY',
  value: 'abc',
  ambiguous: false,
  ...overrides,
})

afterEach(() => (document.body.innerHTML = ''))

async function open(rows: SkippedRow[]) {
  // The dialog's close button has a tooltip: it needs the provider of the app
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(SkippedRowsDialog, { rows })) }, { attachTo: document.body })
  await wrapper.get('button').trigger('click')
  await flushPromises()
  return { wrapper, listed: [...document.querySelectorAll('li')].map((item) => item.lastElementChild!.textContent?.trim()) }
}

describe('SkippedRowsDialog', () => {
  it('says why each line was not read', async () => {
    // Sales 32 · case 06
    const { wrapper, listed } = await open([
      row(2, { reason: 'MISSING_CODE', code: '', value: null }),
      row(3, { reason: 'MISSING_NAME', name: '', value: null }),
      row(4, { value: null }),
      row(5),
      row(6, { value: '1.200', ambiguous: true }),
      row(7, { value: 'R$ 12.500', ambiguous: true }),
      row(8, { value: undefined }),
    ])

    expect(listed).toEqual([
      'Sem código',
      'Sem nome',
      'Quantidade vazia',
      'Quantidade inválida: “abc”',
      '“1.200” pode ser 1200 ou 1,2',
      '“R$ 12.500” pode ser 12500 ou 12,5',
      'Quantidade inválida',
    ])
    expect(wrapper.text()).toContain('7 linhas não lidas')
    wrapper.unmount()
  })

  it('writes one line in the singular', async () => {
    // Sales 32 · case 06
    const wrapper = mount(SkippedRowsDialog, { props: { rows: [row(2)] } })

    expect(wrapper.text()).toContain('1 linha não lida')
    expect(wrapper.get('button').text()).toBe('Ver linhas')
  })
})
