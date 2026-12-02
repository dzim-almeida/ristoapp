import { describe, expect, it } from 'vitest'

import { formatDateTime, formatJoinedAt, formatLastActivity, passwordStrength } from './utils'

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

describe('account dates (Auth 23)', () => {
  // A fixed "now" in the local zone: the screen formats in the browser zone
  const now = new Date(2026, 11, 2, 15, 30)

  it('formats the entry date as dd/mm/aaaa', () => {
    expect(formatJoinedAt(new Date(2023, 0, 10, 9, 0).toISOString())).toBe('10/01/2023')
  })

  it.each([
    [new Date(2026, 11, 2, 8, 5), 'hoje, 08:05'],
    [new Date(2026, 11, 1, 22, 40), 'ontem, 22:40'],
    [new Date(2026, 10, 28, 7, 0), '28/11, 07:00'],
  ])('writes the last activity of %s as "%s"', (date, text) => {
    // Auth 23 §4.3
    expect(formatLastActivity(date.toISOString(), now)).toBe(text)
  })

  it('formats the terms acceptance with date and time', () => {
    expect(formatDateTime(new Date(2026, 8, 15, 14, 2).toISOString())).toBe('15/09/2026, 14:02')
  })
})
