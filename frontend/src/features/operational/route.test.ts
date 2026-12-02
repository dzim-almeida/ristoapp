import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { routes } from '@/router'

import { DEVICES_ROUTE_NAME, MY_PIN_ROUTE_NAME } from './constants'

function appRouter() {
  return createRouter({ history: createMemoryHistory(), routes })
}

describe('operational settings routes', () => {
  it('puts the devices under Configurações › Restaurante, for admins only', () => {
    // Operational 06 §9 and NAV-03 §3: the page declares its own roles
    const resolved = appRouter().resolve({ name: DEVICES_ROUTE_NAME })

    expect(resolved.path).toBe('/configuracoes/dispositivos')
    expect(resolved.matched.flatMap((record) => record.meta.roles ?? [])).toEqual(['admin'])
    expect(resolved.meta.title).toBe('Dispositivos operacionais')
    expect(resolved.meta.settingsGroup).toBe('restaurant')
  })

  it('puts Meu PIN under Configurações › Minha Conta, for cooks only', () => {
    // NAV-03 §3
    const resolved = appRouter().resolve({ name: MY_PIN_ROUTE_NAME })

    expect(resolved.path).toBe('/configuracoes/meu-pin')
    expect(resolved.matched.flatMap((record) => record.meta.roles ?? [])).toEqual(['cook'])
    expect(resolved.meta.settingsGroup).toBe('account')
  })

  it.each([
    ['/minha-conta/meu-pin', '/configuracoes/meu-pin'],
    ['/minha-conta', '/configuracoes'],
  ])('redirects %s to %s', async (from, to) => {
    // NAV-03 case 5
    const router = appRouter()

    await router.push(from)

    expect(router.currentRoute.value.path).toBe(to)
  })
})
