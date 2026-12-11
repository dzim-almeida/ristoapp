import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { GROUPS } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn, testRouter } from '../test-support/test-utils'
import GroupsTable from './GroupsTable.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountTable(props: Record<string, unknown> = {}, role: Role = 'admin') {
  signIn(role)
  const router = testRouter()
  await router.push('/contagem/grupos')
  const events: Record<string, unknown[]> = {}
  const on = (name: string) => (...args: unknown[]) => ((events[name] ??= []).push(args))
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(GroupsTable, { groups: GROUPS, ...props, onRetry: on('retry'), onClearFilters: on('clearFilters') }),
        ),
    },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  await flushPromises()
  return { events }
}

const rows = () => wrapper!.findAll('tbody tr')
const part = (row: number, name: string) => rows()[row]!.find(`[data-part="${name}"]`)
const headers = () => wrapper!.findAll('thead th').map((th) => th.text())

describe('GroupsTable', () => {
  it('shows each group as the frame', async () => {
    // Stock-Count 08 · case 06
    await mountTable()

    expect(rows()).toHaveLength(5)
    expect(part(0, 'name').text()).toBe('Insumos Secos e Grãos')
    expect(part(0, 'name').attributes('href')).toBe(`/contagem/grupos/${GROUPS[0]!.id}`)
    expect(part(0, 'description').text()).toBe('Farinhas, grãos, açúcares e especiarias')
    expect(part(0, 'items').text()).toBe('18')
    expect(part(0, 'routines').text()).toBe('Estoque Semanal Geral')
    expect(part(2, 'routines').text()).toBe('Estoque Semanal Geral, Carnes e Proteínas, Auditoria Mensal, +1')
    expect(part(3, 'routines').text()).toBe('Sem rotina')
    expect(part(0, 'updated').text()).toBe('12/11/2026')
    expect(part(0, 'status').text()).toBe('Ativo')
    expect(part(4, 'status').text()).toBe('Inativo')
    expect(rows()[4]!.classes().join(' ')).toMatch(/opacity|muted/)
  })

  it('hides the management columns and the menu from the stockist', async () => {
    // Stock-Count 08 · case 07
    await mountTable({}, 'stockist')

    expect(headers()).toEqual(['Grupo', 'Insumos', 'Situação'])
    expect(rows()[0]!.find('button').exists()).toBe(false)
    expect(part(0, 'name').element.tagName).not.toBe('A')
  })

  it('shows the empty, filtered and error states of frame 10', async () => {
    // Stock-Count 08 · case 08
    await mountTable({ groups: [] })
    expect(wrapper!.text()).toContain('Nenhum grupo cadastrado')
    expect(wrapper!.text()).toContain('Agrupe insumos por local ou tipo para organizar a ordem da contagem.')
    expect(wrapper!.findAll('button').map((button) => button.text())).toContain('Novo grupo')
    wrapper!.unmount()

    await mountTable({ groups: [] }, 'stockist')
    expect(wrapper!.text()).toContain('Nenhum grupo cadastrado')
    expect(wrapper!.findAll('button').map((button) => button.text())).not.toContain('Novo grupo')
    wrapper!.unmount()

    let { events } = await mountTable({ groups: [], hasFilters: true })
    expect(wrapper!.text()).toContain('Nenhum grupo encontrado')
    expect(wrapper!.text()).toContain('Nenhum resultado para os filtros aplicados. Ajuste a busca ou limpe os filtros.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    expect(events.clearFilters).toHaveLength(1)
    wrapper!.unmount()

    ;({ events } = await mountTable({ groups: [], error: true }))
    expect(wrapper!.text()).toContain('Não foi possível carregar os grupos')
    expect(wrapper!.text()).toContain('Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    expect(events.retry).toHaveLength(1)
  })
})

describe('GroupsTable on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())
  const cards = () => wrapper!.findAll('[data-part="card"]')

  it('turns each group into a card with the description, item count and badge', async () => {
    // Stock-Count 13 · case 11
    mockScreenWidth(390)
    await mountTable()

    expect(wrapper!.find('table').exists()).toBe(false)
    expect(cards()).toHaveLength(5)
    const first = (part: string) => cards()[0]!.find(`[data-part="${part}"]`)
    expect(first('name').attributes('href')).toBe(`/contagem/grupos/${GROUPS[0]!.id}`)
    expect(first('description').text()).toBe('Farinhas, grãos, açúcares e especiarias')
    expect(first('items').text()).toBe('18 insumos')
    expect(first('status').text()).toBe('Ativo')
    expect(cards()[4]!.classes()).toContain('text-text-muted')
    expect(cards()[0]!.find('button[aria-label^="Ações do grupo"]').exists()).toBe(true)
  })

  it('gives the stockist cards without menu nor link', async () => {
    // Stock-Count 13 · case 11
    mockScreenWidth(390)
    await mountTable({}, 'stockist')

    expect(cards()).toHaveLength(5)
    expect(cards()[0]!.find('[data-part="name"]').element.tagName).toBe('SPAN')
    expect(wrapper!.find('button[aria-label^="Ações do grupo"]').exists()).toBe(false)
  })
})
