import { describe, expect, it } from 'vitest'

import { parseRedirect } from './redirect.schema'

describe('parseRedirect', () => {
  it.each([
    ['case 09: internal path with query', '/estoque?aba=2', '/estoque?aba=2'],
    ['case 10: absolute URL', 'https://site-falso.com', null],
    ['case 11: protocol-relative URL', '//site-falso.com', null],
    ['case 12: backslash', '/\\site-falso.com', null],
    ['case 13: back to login', '/login?redirect=/x', null],
    ['registration page', '/cadastro', null],
    ['case 14: repeated query', ['/estoque', '/outro'], '/estoque'],
    ['case 15: missing', undefined, null],
    ['empty', '', null],
    ['too long', `/${'x'.repeat(2048)}`, null],
  ])('%s', (_name, raw, expected) => {
    expect(parseRedirect(raw)).toBe(expected)
  })
})

describe('parseRedirect and the password step (Spec 15)', () => {
  it('never returns to /nova-senha', () => {
    // case 13
    expect(parseRedirect('/nova-senha')).toBeNull()
  })
})

describe('parseRedirect and the password recovery (Auth 21)', () => {
  it('never returns to /recuperar-senha', () => {
    // Auth 21 · case 11
    expect(parseRedirect('/recuperar-senha')).toBeNull()
  })
})
