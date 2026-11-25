import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { createMemoryHistory, createRouter, type LocationQuery } from 'vue-router'

import { parseMovementPreset, useMovementPreset } from './useMovementPreset'

const ITEM = '3f2a1b4c-5d6e-4f70-8a9b-0c1d2e3f4a5b'
const LOT = '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e84'

function adjustment(overrides: Record<string, string | string[]> = {}): LocationQuery {
  return { novo: 'ajuste', insumo: ITEM, sentido: 'reducao', quantidade: '7', motivo: 'Contagem CT-0031', ...overrides }
}

describe('parseMovementPreset', () => {
  it('reads a valid adjustment', () => {
    // Transactions 19 · case 01
    expect(parseMovementPreset(adjustment(), true)).toEqual({
      kind: 'adjustment',
      itemId: ITEM,
      direction: 'decrease',
      quantity: '7',
      reason: 'Contagem CT-0031',
    })
  })

  it('reads sentido=aumento as an increase', () => {
    // Transactions 19 · case 02
    expect(parseMovementPreset(adjustment({ sentido: 'aumento' }), true)).toMatchObject({ direction: 'increase' })
  })

  it.each([
    ['insumo', 'not-a-uuid'],
    ['sentido', 'subir'],
    // Inherited names of a plain object are not directions
    ['sentido', 'constructor'],
    ['sentido', 'toString'],
  ])('refuses an invalid %s', (key, value) => {
    // Transactions 19 · case 03
    expect(parseMovementPreset(adjustment({ [key]: value }), true)).toBeNull()
  })

  it.each(['0', '0.000', '-1', '7kg', 'abc', '1.2345', '1000000', '999999.9991', ''])(
    'refuses the quantity "%s"',
    (quantidade) => {
      // Transactions 19 · case 04
      expect(parseMovementPreset(adjustment({ quantidade }), true)).toBeNull()
    },
  )

  it.each(['0.25', '999999.999', '12.5'])('accepts the quantity "%s"', (quantidade) => {
    expect(parseMovementPreset(adjustment({ quantidade }), true)).toMatchObject({ quantity: quantidade })
  })

  it.each(['ab', 'x'.repeat(201), '      '])('refuses the reason "%s"', (motivo) => {
    // Transactions 19 · case 05
    expect(parseMovementPreset(adjustment({ motivo }), true)).toBeNull()
  })

  it('trims the reason', () => {
    // Transactions 19 · case 05
    expect(parseMovementPreset(adjustment({ motivo: '  Contagem 1  ' }), true)).toMatchObject({ reason: 'Contagem 1' })
  })

  it.each(['novo', 'insumo', 'sentido', 'quantidade', 'motivo'])('refuses the adjustment without %s', (key) => {
    // Transactions 19 · case 06
    const query = adjustment()
    delete query[key]
    expect(parseMovementPreset(query, true)).toBeNull()
  })

  it('returns null for another novo or no query', () => {
    expect(parseMovementPreset({ novo: 'entrada', insumo: ITEM }, true)).toBeNull()
    expect(parseMovementPreset({}, true)).toBeNull()
  })

  it('keeps the exit shortcut of the lot page', () => {
    // Transactions 19 · case 07
    expect(parseMovementPreset({ novo: 'saida', insumo: ITEM, lote: LOT }, true)).toEqual({
      kind: 'exit',
      itemId: ITEM,
      lotId: LOT,
    })
    expect(parseMovementPreset({ novo: 'saida', insumo: ITEM }, true)).toEqual({ kind: 'exit', itemId: ITEM, lotId: null })
  })

  it('takes the first of a repeated value', () => {
    // Transactions 19 · case 08
    const other = '9e8d7c6b-5a4f-4e3d-8c2b-1a0f9e8d7c6b'
    expect(parseMovementPreset(adjustment({ insumo: [ITEM, other] }), true)).toMatchObject({ itemId: ITEM })
  })

  it('returns null when the person cannot move stock', () => {
    // Transactions 19 · case 09
    expect(parseMovementPreset(adjustment(), false)).toBeNull()
    expect(parseMovementPreset({ novo: 'saida', insumo: ITEM }, false)).toBeNull()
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

describe('useMovementPreset', () => {
  it('opens on a valid shortcut and clear() keeps the other parameters', async () => {
    // Transactions 19 · case 10
    const query = new URLSearchParams({ ...(adjustment() as Record<string, string>), busca: 'file', pagina: '2' })
    const { router, api } = await mountWithRouter(`/movimentacoes?${query.toString()}`)

    expect(api.open.value).toBe(true)
    expect(api.preset.value).toMatchObject({ kind: 'adjustment', quantity: '7' })

    api.clear()
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ busca: 'file', pagina: '2' })
  })

  it('clears the shortcut when the panel closes', async () => {
    const { router, api } = await mountWithRouter(`/movimentacoes?novo=saida&insumo=${ITEM}&lote=${LOT}&busca=file`)

    api.open.value = false
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ busca: 'file' })
    expect(api.preset.value).toBeNull()
  })

  it('does not open and cleans the URL on an invalid shortcut', async () => {
    const { router, api } = await mountWithRouter(`/movimentacoes?novo=ajuste&insumo=${ITEM}&sentido=reducao&quantidade=0&motivo=Contagem&pagina=3`)

    expect(api.open.value).toBe(false)
    expect(api.preset.value).toBeNull()
    expect(router.currentRoute.value.query).toEqual({ pagina: '3' })
  })

  it('does not open for someone who cannot move stock', async () => {
    const { api } = await mountWithRouter(`/movimentacoes?novo=saida&insumo=${ITEM}`, false)

    expect(api.open.value).toBe(false)
  })

  it('leaves a URL without a shortcut alone', async () => {
    const { router, api } = await mountWithRouter('/movimentacoes?busca=file')

    expect(api.open.value).toBe(false)
    expect(router.currentRoute.value.query).toEqual({ busca: 'file' })
  })
})
