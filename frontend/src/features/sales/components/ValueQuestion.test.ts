import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseButton } from '@/shared/components'

import { VALUE_QUESTION } from '../fixtures'
import ValueQuestion from './ValueQuestion.vue'

const buttons = (wrapper: ReturnType<typeof mount>) => wrapper.findAllComponents(BaseButton)

describe('ValueQuestion', () => {
  it('asks with the example of the file and what each answer would give', async () => {
    // Sales 32 · case 01
    const wrapper = mount(ValueQuestion, { props: { question: VALUE_QUESTION } })
    const text = wrapper.text()

    expect(text).toContain('A coluna “Valor” é o preço de cada unidade ou o total vendido?')
    expect(text).toContain('Exemplo do arquivo: PIZZA CALABRESA G, 42 vendidos, com 2.058,00 na coluna.')
    expect(text).toContain('Se for o preço de cada unidade, o faturamento do arquivo é R$ 86.436,00.')
    expect(text).toContain('Se for o total vendido, o faturamento do arquivo é R$ 2.058,00.')
    expect(text).toContain('Compare com o total do caixa. A resposta fica salva para os próximos arquivos.')
    expect(buttons(wrapper).map((button) => button.text())).toEqual(['É por unidade', 'É o total'])

    await buttons(wrapper)[0]!.trigger('click')
    await buttons(wrapper)[1]!.trigger('click')
    expect(wrapper.emitted('answer')).toEqual([['unit'], ['total']])
  })

  it('shows the chosen answer loading and the other off while it reads', () => {
    // Sales 32 · case 01
    const wrapper = mount(ValueQuestion, { props: { question: VALUE_QUESTION, answering: 'total' } })

    expect(buttons(wrapper).map((button) => [button.props('loading'), button.props('disabled')])).toEqual([
      [false, true],
      [true, false],
    ])
  })

  it('says when the answer could not be read, with both buttons back', () => {
    const error = 'Não foi possível ler o arquivo com essa escolha. Tente de novo.'
    const wrapper = mount(ValueQuestion, { props: { question: VALUE_QUESTION, error } })

    expect(wrapper.text()).toContain(error)
    expect(buttons(wrapper).every((button) => !button.props('loading') && !button.props('disabled'))).toBe(true)
  })

  it('takes the name of the column and writes one sold in the singular', () => {
    const question = { ...VALUE_QUESTION, column: 'Vlr', quantity: '1.000' }
    const wrapper = mount(ValueQuestion, { props: { question } })

    expect(wrapper.text()).toContain('A coluna “Vlr” é o preço')
    expect(wrapper.text()).toContain('1 vendido, com')
  })
})
