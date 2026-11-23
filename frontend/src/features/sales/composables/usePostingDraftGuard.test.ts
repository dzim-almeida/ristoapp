import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { NEW_POSTING_ROUTE_NAME } from '../constants'
import { importResult } from '../fixtures'
import { usePostingDraftStore } from '../store'
import { DRAFT_LOST_NOTICE, usePostingDraftGuard } from './usePostingDraftGuard'

async function guard() {
  const stub = { render: () => null }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: stub },
      { path: '/vendas/novo/pareamento', name: 'next', component: stub },
    ],
  })
  await router.push('/vendas/novo/pareamento')
  let allowed: boolean | undefined
  mount(defineComponent({ setup: () => ((allowed = usePostingDraftGuard()), () => null) }), { global: { plugins: [router] } })
  await new Promise((resolve) => setTimeout(resolve, 0))
  return { router, allowed }
}

describe('usePostingDraftGuard', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('sends a step without the upload back to it, with the notice', async () => {
    // Sales 11 §9.9
    const { router, allowed } = await guard()

    expect(allowed).toBe(false)
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
    expect(router.options.history.state.salesNotice).toBe(DRAFT_LOST_NOTICE)
  })

  it('lets a step with the upload stay', async () => {
    usePostingDraftStore().setImport(importResult(), new File(['x'], 'curva.csv'))
    const { router, allowed } = await guard()

    expect(allowed).toBe(true)
    expect(router.currentRoute.value.name).toBe('next')
  })
})
