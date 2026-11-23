import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { importResult } from '../fixtures'
import FileDropzone from './FileDropzone.vue'

function choose(wrapper: ReturnType<typeof mount>, file: File) {
  const input = wrapper.get('input[type="file"]')
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
  return input.trigger('change')
}

describe('FileDropzone', () => {
  it('refuses a PDF and a file over 5 MB without sending them', async () => {
    // Sales 11 · case 11
    const wrapper = mount(FileDropzone, { props: { file: null, productsCount: 0 } })

    await choose(wrapper, new File(['%PDF'], 'relatorio.pdf', { type: 'application/pdf' }))
    expect(wrapper.get('[data-part="file-error"]').text()).toContain('Use um arquivo CSV ou Excel (.xlsx) do relatório de vendas do caixa.')

    const big = new File(['x'], 'curva.csv')
    Object.defineProperty(big, 'size', { value: 6 * 1024 * 1024 })
    await choose(wrapper, big)
    expect(wrapper.get('[data-part="file-error"]').text()).toContain('O arquivo passa de 5 MB. Gere o relatório de um período menor.')
    expect(wrapper.emitted('choose')).toBeUndefined()

    await choose(wrapper, new File(['codigo'], 'curva.CSV'))
    expect(wrapper.emitted('choose')).toHaveLength(1)
  })

  it('shows the file read, with its size, format and products', () => {
    // Sales 11 · case 12
    const wrapper = mount(FileDropzone, { props: { file: importResult().file, productsCount: 169 } })

    expect(wrapper.get('[data-part="file-name"]').text()).toBe('curva_abc_de_vendas_17_11_2026.csv')
    expect(wrapper.get('[data-part="file-meta"]').text()).toBe('14 KB · CSV · 169 produtos lidos')
    expect(wrapper.findAll('button').some((button) => button.text() === 'Trocar arquivo')).toBe(true)
    expect(wrapper.text()).toContain('Até 5 MB e 5.000 linhas, em CSV ou Excel (.xlsx).')
  })

  it('offers the drop area before a file', () => {
    const wrapper = mount(FileDropzone, { props: { file: null, productsCount: 0 } })

    expect(wrapper.text()).toContain('Arraste o arquivo aqui ou escolha no computador')
    expect(wrapper.get('input[type="file"]').attributes('accept')).toBe('.csv,.xlsx')
  })

  it('keeps the file read while another one is read, and says so', () => {
    // Code review of Sales 11: replacing a file showed no reading state
    const wrapper = mount(FileDropzone, { props: { file: importResult().file, productsCount: 169, reading: true } })

    expect(wrapper.find('[data-part="file"]').exists()).toBe(true)
    expect(wrapper.get('[data-part="replacing"]').text()).toContain('Lendo o arquivo...')
    expect(wrapper.findAll('button').find((button) => button.text().includes('Trocar arquivo'))!.attributes()).toHaveProperty('disabled')
  })
})
