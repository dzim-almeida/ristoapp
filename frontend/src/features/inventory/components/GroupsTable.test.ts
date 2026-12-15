import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import type { Group } from '../types'
import GroupsTable from './GroupsTable.vue'

const GROUP: Group = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Secos',
  is_system: false,
  counts_in_cmv: true,
  category_count: 3,
  item_count: 19,
  created_at: '2026-10-07T15:00:00Z',
  updated_at: '2026-10-07T15:00:00Z',
}

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/estoque/grupos/:groupId', name: 'estoque-grupo', component: { render: () => null } }],
})

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountTable(groups: Group[]) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(GroupsTable, { groups, canWrite: true })) },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  return wrapper
}

describe('GroupsTable: CMV column (Inventory 51)', () => {
  it('shows "Conta no CMV" for a marked group and "Fora do CMV" for an unmarked one', () => {
    // case 01
    mountTable([GROUP, { ...GROUP, id: '1c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Limpeza', counts_in_cmv: false }])

    const [marked, unmarked] = wrapper!.findAll('tbody tr')
    expect(wrapper!.findAll('thead th').map((cell) => cell.text())).toContain('CMV')
    expect(marked!.findAll('td')[1]!.text()).toBe('Conta no CMV')
    expect(unmarked!.findAll('td')[1]!.text()).toBe('Fora do CMV')
  })

  it('also shows the badge under the name, for the small screens that hide the column', () => {
    mountTable([GROUP])

    const nameCell = wrapper!.get('tbody tr').findAll('td')[0]!
    expect(nameCell.text()).toContain('Conta no CMV')
    expect(nameCell.find('.md\\:hidden').exists()).toBe(true)
  })
})
