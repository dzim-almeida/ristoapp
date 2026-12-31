import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { createMemoryHistory, createRouter, RouterView } from 'vue-router'

import { useLeaveGuard } from './useLeaveGuard'

async function setup() {
  const dirty = ref(false)
  let guard!: ReturnType<typeof useLeaveGuard>
  const Form = defineComponent({
    setup() {
      guard = useLeaveGuard(() => dirty.value)
      return () => null
    },
  })
  const page = { render: () => null }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/form', component: Form },
      { path: '/other', component: page },
      { path: '/login', name: 'login', component: page },
    ],
  })
  await router.push('/form')
  const wrapper = mount({ render: () => h(RouterView) }, { global: { plugins: [router] } })
  await flushPromises()
  const go = async (path: string) => {
    await router.push(path)
    await flushPromises()
    return router.currentRoute.value.path
  }
  const closeTab = () => {
    const event = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(event)
    return event.defaultPrevented
  }
  return { dirty, guard: () => guard, go, closeTab, router, wrapper }
}

describe('useLeaveGuard', () => {
  it('lets a clean form go', async () => {
    const { go, closeTab, wrapper } = await setup()
    expect(closeTab()).toBe(false)
    expect(await go('/other')).toBe('/other')
    wrapper.unmount()
  })

  it('asks before leaving a changed form, and goes where asked once confirmed', async () => {
    const { dirty, guard, go, closeTab, router, wrapper } = await setup()
    dirty.value = true
    expect(closeTab()).toBe(true)
    expect(await go('/other')).toBe('/form')
    expect(guard().confirmOpen.value).toBe(true)
    guard().leave()
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/other')
    expect(guard().confirmOpen.value).toBe(false)
    wrapper.unmount()
  })

  it('never holds the way to the login, nor the leave after a finished action', async () => {
    const { dirty, guard, go, wrapper } = await setup()
    dirty.value = true
    expect(await go('/login')).toBe('/login')
    await go('/form')
    guard().allowNextLeave()
    expect(await go('/other')).toBe('/other')
    wrapper.unmount()
  })
})
