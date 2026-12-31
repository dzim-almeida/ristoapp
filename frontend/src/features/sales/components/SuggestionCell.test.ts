import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { pairingProduct, RECIPE_CALABRESA, RESALE_SUGGESTION } from '../fixtures'
import type { PairingProduct } from '../types'
import SuggestionCell from './SuggestionCell.vue'

type Suggestion = NonNullable<PairingProduct['suggestion']>

const recipe = (confidence: Suggestion['confidence'], reason: Suggestion['reason']): Suggestion => ({
  kind: 'recipe',
  recipe: RECIPE_CALABRESA,
  item: null,
  similarity: '0.900',
  confidence,
  reason,
})
const ignore = (reason: Suggestion['reason']): Suggestion => ({ kind: 'ignore', recipe: null, item: null, similarity: null, confidence: 'high', reason })

const parts = (suggestion: Suggestion | null) => {
  const wrapper = mount(SuggestionCell, { props: { product: pairingProduct({ suggestion, status: suggestion ? 'suggested' : 'pending' }) } })
  const text = (part: string) => wrapper.find(`[data-part="${part}"]`).text()
  return [text('suggestion-target'), text('suggestion-confidence'), text('suggestion-reason')]
}

describe('SuggestionCell', () => {
  it('says where the suggestion points, how sure it is and why', () => {
    // Sales 19 · case 03 (D3)
    expect(parts(recipe('high', 'SAME_NAME'))).toEqual(['Ficha · Pizza de Calabresa G · REC-014', 'Alta confiança', 'Mesmo nome da ficha.'])
    expect(parts(recipe('high', 'SIMILAR_NAME'))[2]).toBe('Nome quase igual ao da ficha.')
    expect(parts(recipe('review', 'SIMILAR_NAME')).slice(1)).toEqual(['Revisar', 'Nome parecido: confira antes de aceitar.'])
    expect(parts(ignore('PLACEHOLDER_PRICE'))).toEqual(['Ignorar o produto', 'Sugere ignorar', 'Opção de R$ 0,01: costuma ser marcador do caixa.'])
    expect(parts(ignore('PLACEHOLDER_NAME'))[2]).toBe('Nome entre parênteses: costuma ser marcador do caixa.')
  })

  it('points to a resale item with its own reasons', () => {
    // Sales 32 · case 13
    const target = 'Revenda · Coca-Cola lata 350 ml'
    expect(parts(RESALE_SUGGESTION)).toEqual([target, 'Alta confiança', 'Mesmo nome do item de revenda.'])
    expect(parts({ ...RESALE_SUGGESTION, reason: 'SIMILAR_NAME' })[2]).toBe('Nome quase igual ao do item de revenda.')
    expect(parts({ ...RESALE_SUGGESTION, confidence: 'review', reason: 'SIMILAR_NAME' }).slice(1)).toEqual([
      'Revisar',
      'Nome parecido: confira antes de aceitar.',
    ])
  })

  it('says when there is no suggestion', () => {
    const wrapper = mount(SuggestionCell, { props: { product: pairingProduct() } })
    expect(wrapper.text()).toBe('Sem sugestão')
  })
})
