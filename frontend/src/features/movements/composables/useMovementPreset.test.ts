import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { isGoneShortcut, useMovementPreset } from './useMovementPreset'

const ITEM = '3f2a1b4c-5d6e-4f70-8a9b-0c1d2e3f4a5b'
const LOT = '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e84'

// Transactions 20 D4: the shortcuts of Transactions 14 and 19 open nothing and the page says why

describe('isGoneShortcut', () => {
  it('knows the Saída and the Ajuste of a person who could move stock', () => {
    expect(isGoneShortcut({ novo: 'saida' }, true)).toBe(true)
    expect(isGoneShortcut({ novo: 'ajuste' }, true)).toBe(true)
    expect(isGoneShortcut({ novo: ['ajuste', 'saida'] }, true)).toBe(true)
    expect(isGoneShortcut({ novo: 'saida' }, false)).toBe(false)
    expect(isGoneShortcut({ novo: 'entrada' }, true)).toBe(false)
    expect(isGoneShortcut({}, true)).toBe(false)
  })
})

async function mountWithRouter(path: string, canMove = true) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } }],
  })
  await router.push(path)
  let api!: ReturnType<typeof useMovementPreset>
  const Host = defineComponent({
    setup() {
      api = useMovementPreset(ref(canMove))
      return () => h('div')
    },
  })
  const wrapper = mount(Host, { global: { plugins: [router] } })
  await flushPromises()
  return { router, api, wrapper }
}

describe('useMovementPreset (Transactions 20 · case 04)', () => {
  it('refuses ?novo=ajuste and keeps the other parameters', async () => {
    const query = new URLSearchParams({ novo: 'ajuste', insumo: ITEM, sentido: 'reducao', quantidade: '7', motivo: 'Contagem', busca: 'file', pagina: '2' })
    const { router, api } = await mountWithRouter(`/movimentacoes?${query.toString()}`)

    expect(api.refused.value).toBe(true)
    expect(router.currentRoute.value.query).toEqual({ busca: 'file', pagina: '2' })
  })

  it('refuses ?novo=saida of the lot page', async () => {
    const { router, api } = await mountWithRouter(`/movimentacoes?novo=saida&insumo=${ITEM}&lote=${LOT}&busca=file`)

    expect(api.refused.value).toBe(true)
    expect(router.currentRoute.value.query).toEqual({ busca: 'file' })
  })

  it('cleans the URL without a word for someone who cannot move stock', async () => {
    const { router, api } = await mountWithRouter(`/movimentacoes?novo=saida&insumo=${ITEM}`, false)

    expect(api.refused.value).toBe(false)
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('leaves a URL without a shortcut alone', async () => {
    const { router, api } = await mountWithRouter('/movimentacoes?busca=file')

    expect(api.refused.value).toBe(false)
    expect(router.currentRoute.value.query).toEqual({ busca: 'file' })
  })
})
