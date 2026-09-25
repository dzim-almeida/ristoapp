import { describe, expect, it } from 'vitest'

import { passwordStrength } from './utils'

// Context: name "Carlos", e-mail "carlos@x.com" (local part), trade name "Bella"
const context = ['Carlos', 'carlos', 'Bella']

describe('passwordStrength', () => {
  it.each([
    ['case 21: empty', '', 0],
    ['case 22: short', 'abc', 1],
    ['case 23: common word', 'senha123', 1],
    ['case 24: contains the name', 'carlos2026!', 1],
    ['case 25: trade name and common word', 'bella-restaurante', 1],
    ['case 26: 8 lowercase letters', 'mesaazul', 1],
    ['case 27a: letters and digits', 'mesaazul42', 2],
    ['case 27: long with 3+ classes', 'Mesa-Azul-42', 4],
    ['case 28: long passphrase', 'prato de sopa quente no inverno', 4],
  ])('%s', (_name, password, level) => {
    expect(passwordStrength(password, context)).toBe(level)
  })

  it('ignores context entries shorter than 3 characters', () => {
    expect(passwordStrength('ab-mesa-azul-42', ['ab'])).toBe(4)
  })
})
