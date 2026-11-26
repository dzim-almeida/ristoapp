import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { readGroupsQuery, toGroupsQuery } from '../schemas/filters.schema'
import { useGroupsFilters } from './useGroupsFilters'

const CATEGORY = '1a2b3c4d-5e6f-4071-8293-a4b5c6d7e8f9'

async function setup(path: string) {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/contagem/grupos', component: { render: () => null } }] })
  await router.push(path)
  let api!: ReturnType<typeof useGroupsFilters>
  mount(
    defineComponent({
      setup() {
        api = useGroupsFilters()
        return () => h('div')
      },
    }),
    { global: { plugins: [router] } },
  )
  return { router, api }
}

describe('groups filters', () => {
  it('reads the filters of the URL and writes them back', () => {
    // Stock-Count 08 · case 05
    const query = { busca: 'bebidas', categoria: CATEGORY, situacao: 'inativo', pagina: '2' }
    const filters = readGroupsQuery(query)

    expect(filters).toEqual({ search: 'bebidas', categoryId: CATEGORY, status: 'inactive', page: 2 })
    expect(toGroupsQuery(filters)).toEqual(query)
    expect(toGroupsQuery(readGroupsQuery({}))).toEqual({})
  })

  it('falls back to the default of each invalid value', () => {
    // Stock-Count 08 · case 05
    expect(readGroupsQuery({ categoria: 'x', situacao: 'arquivado', pagina: '0' })).toEqual({
      search: '',
      categoryId: null,
      status: null,
      page: 1,
    })
  })

  it('goes back to page 1 when a filter changes and clears everything', async () => {
    const { router, api } = await setup('/contagem/grupos?pagina=3')

    await api.setFilter({ status: 'active' })
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ situacao: 'ativo' })
    expect(api.hasActiveFilters.value).toBe(true)

    await api.setPage(2)
    expect(router.currentRoute.value.query).toEqual({ situacao: 'ativo', pagina: '2' })

    await api.clear()
    expect(router.currentRoute.value.query).toEqual({})
  })
})
