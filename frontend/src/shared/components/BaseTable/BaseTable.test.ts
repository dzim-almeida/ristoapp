import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import BaseTable from './BaseTable.vue'
import type { TableColumn } from './types'

interface Person {
  id: string
  name: string
  role: string
  active: boolean
}

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Colaborador' },
  { key: 'role', label: 'Cargo' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const ROWS: Person[] = [
  { id: 'a', name: 'Beatriz Lima', role: 'Administrador', active: true },
  { id: 'b', name: 'Gabriel Toledo', role: 'Estoquista', active: false },
]

function mountTable(props: Record<string, unknown> = {}, slots: Record<string, unknown> = {}) {
  return mount(BaseTable, {
    props: { columns: COLUMNS, rows: ROWS, rowKey: (row: Person) => row.id, ...props },
    slots,
  } as never)
}

describe('BaseTable', () => {
  it('renders the column headers and one row per item', () => {
    // case 28
    const wrapper = mountTable()

    const headers = wrapper.findAll('th')
    expect(headers.map((th) => th.attributes('scope'))).toEqual(['col', 'col', 'col'])
    expect(headers[0]!.text()).toBe('Colaborador')
    const rows = wrapper.findAll('tbody tr')
    expect(rows).toHaveLength(2)
    expect(rows[0]!.attributes('data-key')).toBe('a')
    expect(rows[1]!.find('td').text()).toBe('Gabriel Toledo')
  })

  it('renders a cell slot with its row', () => {
    // case 29
    const wrapper = mountTable({}, { 'cell-name': ({ row }: { row: Person }) => h('strong', row.name.toUpperCase()) })

    expect(wrapper.find('tbody tr td strong').text()).toBe('BEATRIZ LIMA')
  })

  it('keeps a hidden header for screen readers', () => {
    // case 30
    const wrapper = mountTable()

    const actions = wrapper.findAll('th')[2]!
    expect(actions.find('.sr-only').text()).toBe('Ações')
  })

  it('shows skeleton rows and aria-busy while loading', () => {
    // case 31
    const wrapper = mountTable({ rows: [], loading: true, skeletonRows: 3 })

    expect(wrapper.find('table').attributes('aria-busy')).toBe('true')
    expect(wrapper.findAll('tbody tr')).toHaveLength(3)
    expect(wrapper.find('tbody .animate-pulse').exists()).toBe(true)
  })

  it('keeps the rows, dimmed and busy, while a new page loads', () => {
    const wrapper = mountTable({ loading: true })

    expect(wrapper.find('table').attributes('aria-busy')).toBe('true')
    expect(wrapper.findAll('tbody tr')).toHaveLength(2)
    expect(wrapper.find('tbody').classes()).toContain('opacity-60')
  })

  it('renders the empty slot without rows', () => {
    // case 32
    const wrapper = mountTable({ rows: [] }, { empty: () => h('p', 'Nenhum colaborador encontrado') })

    expect(wrapper.find('tbody').text()).toBe('Nenhum colaborador encontrado')
    expect(wrapper.find('tbody td').attributes('colspan')).toBe('3')
  })

  it('mutes only the rows marked by rowMuted', () => {
    // case 33
    const wrapper = mountTable({ rowMuted: (row: Person) => !row.active })

    const [first, second] = wrapper.findAll('tbody tr')
    expect(first!.classes()).not.toContain('text-text-muted')
    expect(second!.classes()).toContain('text-text-muted')
  })

  it('names the table with a caption', () => {
    // case 34
    const wrapper = mountTable({ caption: 'Membros da equipe' })

    expect(wrapper.find('caption').text()).toBe('Membros da equipe')
  })

  it('keeps the first column fixed while scrolling sideways', () => {
    const wrapper = mountTable()

    expect(wrapper.find('th').classes()).toContain('sticky')
    expect(wrapper.find('tbody td').classes()).toContain('sticky')
  })

  it('tightens the cells while the table is narrower than 1024 px (UI-04 revision 2)', () => {
    // The width is the one of the table, not of the window: the sidebar takes 256 px
    const wrapper = mountTable()

    expect(wrapper.classes()).toContain('@container')
    for (const cell of [...wrapper.findAll('th'), ...wrapper.findAll('td')]) {
      expect(cell.classes()).toEqual(expect.arrayContaining(['px-4', '@5xl:px-6']))
      expect(cell.classes()).not.toContain('px-6')
    }
  })

  it('keeps the column marked sticky visible instead of the first one, and applies the column class', () => {
    const wrapper = mountTable({
      columns: [
        { key: 'role', label: 'Cargo', class: 'hidden sm:table-cell' },
        { key: 'name', label: 'Colaborador', sticky: true },
        { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
      ],
    })

    const [role, name] = wrapper.findAll('th')
    expect(role!.classes()).toEqual(expect.arrayContaining(['hidden', 'sm:table-cell']))
    expect(role!.classes()).not.toContain('sticky')
    expect(name!.classes()).toContain('sticky')
    expect(name!.classes()).toContain('left-0')
  })
})

describe('BaseTable group rows', () => {
  it('opens a full-width group row before the rows that start a group', () => {
    // Sales 12 (user decision 2026-11-20): "Sem valor de venda" and "Mais vendidos" inside the pairing table
    const wrapper = mountTable(
      { groupOf: (row: Person, index: number) => (index === 0 ? 'active' : row.active ? null : 'inactive') },
      { group: ({ group }: { group: string }) => h('span', `Grupo ${group}`) },
    )
    const rows = wrapper.findAll('tbody tr')

    expect(rows.map((row) => row.attributes('data-part') ?? 'row')).toEqual(['group', 'row', 'group', 'row'])
    const header = rows[0]!.get('th')
    expect(header.text()).toBe('Grupo active')
    expect(header.attributes('colspan')).toBe('3')
    expect(header.attributes('scope')).toBe('colgroup')
    expect(rows[2]!.text()).toBe('Grupo inactive')
  })

  it('opens a full-width band under an expanded row', () => {
    // UI 16 · case 01: the pairing picker under its row
    const wrapper = mountTable(
      { rowExpanded: (row: Person) => row.id === 'a' },
      { expanded: ({ row }: { row: Person }) => h('span', `Escolher para ${row.name}`) },
    )
    const rows = wrapper.findAll('tbody tr')

    expect(rows.map((row) => row.attributes('data-part') ?? 'row')).toEqual(['row', 'expanded', 'row'])
    const band = rows[1]!.get('td')
    expect(band.attributes('colspan')).toBe('3')
    expect(band.text()).toBe('Escolher para Beatriz Lima')
  })

  it('has no expanded band without rowExpanded', () => {
    // UI 16 · case 02
    const wrapper = mountTable({}, { expanded: () => h('span', 'x') })
    expect(wrapper.findAll('tbody tr[data-part="expanded"]')).toHaveLength(0)
  })

  it('has no group rows without groupOf', () => {
    expect(mountTable().findAll('tbody tr[data-part="group"]')).toHaveLength(0)
  })

  it('fills a header cell through header-{key}, the others as before', () => {
    // UI 14 · case 16
    const wrapper = mount(BaseTable, {
      props: {
        columns: [
          { key: 'name', label: 'Insumo' },
          { key: 'stock', label: 'Saldo' },
          { key: 'actions', label: 'Ações', hideLabel: true },
        ],
        rows: [],
        rowKey: () => 'x',
      },
      slots: { 'header-stock': '<span data-part="custom">Saldo + marcador</span>' },
    })
    const headers = wrapper.findAll('th')
    expect(headers[0]!.text()).toBe('Insumo')
    expect(headers[1]!.find('[data-part="custom"]').text()).toBe('Saldo + marcador')
    expect(headers[2]!.get('.sr-only').text()).toBe('Ações')
  })
})

describe('BaseTable stacked (Stock-Count 13)', () => {
  const card = { card: ({ row }: { row: Person }) => h('span', { 'data-part': 'card-name' }, row.name) }

  it('renders one card per row in a list named by the caption, without a table', () => {
    // case 1
    const wrapper = mountTable({ stacked: true, caption: 'Equipe' }, card)

    expect(wrapper.find('table').exists()).toBe(false)
    const list = wrapper.get('ul')
    expect(list.attributes('aria-label')).toBe('Equipe')
    expect(wrapper.findAll('[data-part="card"]').map((item) => item.attributes('data-key'))).toEqual(['a', 'b'])
    expect(wrapper.findAll('[data-part="card-name"]').map((item) => item.text())).toEqual(['Beatriz Lima', 'Gabriel Toledo'])
  })

  it('shows skeleton cards while the first load runs', () => {
    // case 2
    const wrapper = mountTable({ stacked: true, rows: [], loading: true }, card)

    expect(wrapper.find('[aria-busy="true"]').exists()).toBe(true)
    expect(wrapper.find('ul').exists()).toBe(false)
  })

  it('shows the empty slot without rows', () => {
    // case 3
    const wrapper = mountTable({ stacked: true, rows: [] }, { ...card, empty: () => h('p', 'Nada por aqui') })

    expect(wrapper.text()).toContain('Nada por aqui')
    expect(wrapper.find('ul').exists()).toBe(false)
  })

  it('keeps the table without the card slot', () => {
    // case 4
    const wrapper = mountTable({ stacked: true })

    expect(wrapper.find('table').exists()).toBe(true)
    expect(wrapper.find('[data-part="stacked"]').exists()).toBe(false)
  })
})
