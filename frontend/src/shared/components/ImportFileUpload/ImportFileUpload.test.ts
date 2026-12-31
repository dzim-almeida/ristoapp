import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ImportFileUpload from './ImportFileUpload.vue'

const csv = () => new File([new Uint8Array(86_000)], 'vendas.csv', { type: 'text/csv' })

function mountUpload(props: Record<string, unknown> = {}, slots: Record<string, string> = {}) {
  return mount(ImportFileUpload, { props: { file: null, reading: false, disabled: false, error: '', ...props }, slots })
}

function chooseThrough(wrapper: ReturnType<typeof mountUpload>, file: File): void {
  const input = wrapper.get('input[type="file"]').element as HTMLInputElement
  Object.defineProperty(input, 'files', { value: [file], configurable: true })
  input.dispatchEvent(new Event('change'))
}

describe('ImportFileUpload', () => {
  it('asks for a file and states the limit while empty', () => {
    const wrapper = mountUpload({ maxRows: '500' })

    expect(wrapper.text()).toContain('Arraste o arquivo aqui ou escolha no computador')
    expect(wrapper.text()).toContain('Até 5 MB e 500 linhas, em CSV ou Excel (.xlsx).')
    expect(wrapper.find('[role="status"]').exists()).toBe(false)
  })

  it('emits the chosen and the dropped file, the same one again too', async () => {
    const wrapper = mountUpload()
    const file = csv()

    chooseThrough(wrapper, file)
    chooseThrough(wrapper, file)
    await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [file] } })

    expect(wrapper.emitted('choose')).toEqual([[file], [file], [file]])
  })

  it('emits nothing while disabled', async () => {
    const wrapper = mountUpload({ disabled: true })

    chooseThrough(wrapper, csv())
    await wrapper.get('[data-part="dropzone"]').trigger('drop', { dataTransfer: { files: [csv()] } })

    expect(wrapper.emitted('choose')).toBeUndefined()
  })

  it('shows the size and the format of the file read, and keeps the limit', () => {
    const wrapper = mountUpload({ file: csv() })

    expect(wrapper.text()).toContain('vendas.csv')
    expect(wrapper.text()).toContain('84 KB · CSV')
    expect(wrapper.text()).toContain('Até 5 MB')
    expect(wrapper.get('button').classes()).toEqual(expect.arrayContaining(['w-full', 'sm:w-auto']))
  })

  it('adds what was read and drops the limit line', () => {
    const wrapper = mountUpload({ file: csv(), contents: '169 produtos' })

    expect(wrapper.text()).toContain('84 KB · CSV · 169 produtos')
    expect(wrapper.text()).not.toContain('Até 5 MB')
  })

  it('keeps the previous file in sight while a new one is read', () => {
    const wrapper = mountUpload({ file: csv(), reading: true })

    expect(wrapper.text()).toContain('vendas.csv')
    expect(wrapper.get('[role="status"]').text()).toContain('Lendo o arquivo…')
  })

  it('says what it is doing when told', () => {
    const wrapper = mountUpload({ reading: true, readingText: 'Ligando os produtos…' })

    expect(wrapper.get('[role="status"]').text()).toContain('Ligando os produtos…')
  })

  it('lists what goes with the error and offers the action under it', () => {
    const wrapper = mountUpload(
      { error: 'Não encontramos a coluna de quantidade.', errorList: ['codigo', 'nome'] },
      { 'error-action': '<a href="#">Abrir lançamento</a>' },
    )

    const alert = wrapper.get('[role="alert"]')
    expect(alert.text()).toContain('Não encontramos a coluna de quantidade.')
    expect(alert.text()).toContain('codigo, nome')
    expect(alert.text()).toContain('Abrir lançamento')
  })

  it('shows only the text of an error without extras', () => {
    const wrapper = mountUpload({ error: 'Arquivo vazio.' }, { 'error-action': '<a href="#">Abrir</a>' })
    const plain = mountUpload({ error: 'Arquivo vazio.' })

    expect(plain.get('[role="alert"]').text()).toBe('Arquivo vazio.')
    expect(wrapper.get('[role="alert"]').text()).toContain('Abrir')
  })
})
