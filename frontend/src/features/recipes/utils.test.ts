import { describe, expect, it } from 'vitest'

import { joinNames, perUnitText, recipesNoun, shelfLifeText } from './utils'

describe('texts of the recipe list (Tech-spec 36)', () => {
  it('names what the footer counts, by the tab and the total (case 8)', () => {
    expect([recipesNoun('final_dish', 1), recipesNoun('final_dish', 38)]).toEqual(['prato', 'pratos'])
    expect([recipesNoun('sub_recipe', 1), recipesNoun('sub_recipe', 12)]).toEqual(['preparo', 'preparos'])
    // The device lists every type
    expect([recipesNoun(null, 1), recipesNoun(null, 50)]).toEqual(['ficha', 'fichas'])
  })

  it('writes a value per unit in the unit of the recipe (case 2)', () => {
    expect(perUnitText('14.2000', 'kg')).toBe('R$ 14,20 / kg')
    expect(perUnitText('0.8450', 'l')).toBe('R$ 0,85 / L')
    expect(perUnitText(null, 'kg')).toBe('—')
  })

  it('writes a shelf life with its conservation mode (case 6)', () => {
    expect(shelfLifeText({ name: 'Quente', shelf_life: { value: 6, unit: 'hours', hours: 6 } })).toBe('Quente\u00a0· 6 horas')
    expect(shelfLifeText({ name: 'Congelado', shelf_life: { value: 1, unit: 'days', hours: 24 } })).toBe('Congelado\u00a0· 1 dia')
  })
})

describe('joinNames', () => {
  it('lists up to three names and counts the others (Tech-spec 37 · case 3)', () => {
    expect(joinNames(['Farinha'])).toBe('Farinha')
    expect(joinNames(['Farinha', 'Sal'])).toBe('Farinha e Sal')
    expect(joinNames(['Farinha', 'Sal', 'Ovo'])).toBe('Farinha, Sal e Ovo')
    expect(joinNames(['Farinha', 'Sal', 'Ovo', 'Leite'])).toBe('Farinha, Sal, Ovo e mais 1')
  })
})
