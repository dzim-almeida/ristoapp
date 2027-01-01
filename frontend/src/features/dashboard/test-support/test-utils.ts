// Only tests import this file.
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

interface SetupOptions {
  path?: string
  /** Names of the destinations that exist in the test. */
  routes?: readonly string[]
  client?: QueryClient
}

const stub = { render: () => null }

/** A router where every address opens, plus the destinations asked. */
export function testRouter(names: readonly string[] = []) {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      ...names.map((name) => ({ path: `/to/${name}/:id*`, name, component: stub })),
      { path: '/:path(.*)*', name: 'any', component: stub },
    ],
  })
}

/** Runs a composable inside a component, with a router and a query client. */
export async function withSetup<T>(use: () => T, { path = '/painel', routes = [], client = new QueryClient() }: SetupOptions = {}) {
  const router = testRouter(routes)
  await router.push(path)
  let api!: T
  const wrapper = mount(
    defineComponent({
      setup() {
        api = use()
        return () => h('div')
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } },
  )
  return { api, router, wrapper, client }
}
