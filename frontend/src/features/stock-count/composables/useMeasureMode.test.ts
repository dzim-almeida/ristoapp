import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { mockScreenWidth } from '../test-support/test-screen'
import { useMeasureLeaveGuard } from './useMeasureLeaveGuard'
import { useMeasureMode } from './useMeasureMode'
import { createSaveTracker } from './useSaveTracker'

let wrapper: VueWrapper
let router: Router
let mode: ReturnType<typeof useMeasureMode>
let guard: ReturnType<typeof useMeasureLeaveGuard>
let tracker = createSaveTracker()
const available = ref(true)
const commit = vi.fn()

const Screen = defineComponent(() => {
  mode = useMeasureMode(available)
  guard = useMeasureLeaveGuard(tracker, { param: 'groupId', mode: mode.active, commit, lost: () => !available.value })
  return () => h('p', mode.active.value ? 'modo' : 'lista')
})

async function open(path: string, width: number | null = 390) {
  if (width) mockScreenWidth(width)
  tracker = createSaveTracker()
  available.value = true
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/fora', component: { render: () => null } },
      { path: '/grupos/:groupId', component: Screen },
    ],
  })
  await router.push(path)
  wrapper = mount({ render: () => h(RouterView) }, { global: { plugins: [router] } })
  await flushPromises()
}
const path = () => router.currentRoute.value.fullPath

afterEach(() => {
  wrapper.unmount()
  commit.mockReset()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('useMeasureMode', () => {
  it('goes in and out by the address, keeping the filters of the list, and a reload stays in the mode', async () => {
    // Stock-Count 70 · case 05
    await open('/grupos/a?aba=pendentes')
    expect(mode.offered.value).toBe(true)
    await mode.enter()
    expect(path()).toBe('/grupos/a?aba=pendentes&modo=medicao')
    expect(wrapper.text()).toBe('modo')
    await mode.exit()
    await flushPromises()
    expect(path()).toBe('/grupos/a?aba=pendentes')
    expect(mode.returned.value).toBe(true)
    wrapper.unmount()

    await open('/grupos/a?modo=medicao')
    expect(wrapper.text()).toBe('modo')
    router.back()
    await flushPromises()
  })

  it('does not exist on a computer, whatever the address says', async () => {
    // Stock-Count 70 · case 05
    await open('/grupos/a?modo=medicao', 1280)
    expect(mode.offered.value).toBe(false)
    expect(wrapper.text()).toBe('lista')
  })

  it('does not open in a group that cannot be measured, and stays open when it stops being so', async () => {
    // Stock-Count 70 · case 05
    await open('/grupos/a')
    available.value = false
    await router.push('/grupos/a?modo=medicao')
    expect(wrapper.text()).toBe('lista')
    available.value = true
    await flushPromises()
    expect(wrapper.text()).toBe('modo')
    available.value = false
    await flushPromises()
    expect(wrapper.text()).toBe('modo')
  })

  it('stays open when the phone turns past the limits', async () => {
    // Stock-Count 70 · case 05
    const listeners: ((event: { matches: boolean }) => void)[] = []
    vi.stubGlobal('matchMedia', () => ({ matches: true, addEventListener: (_: string, listener: (event: { matches: boolean }) => void) => listeners.push(listener), removeEventListener: () => {} }))
    await open('/grupos/a?modo=medicao', null)
    listeners.forEach((listener) => listener({ matches: false }))
    await flushPromises()
    expect(wrapper.text()).toBe('modo')
  })

  it('opens another group with its list under it: back lands on that list, still out of the first group', async () => {
    // Stock-Count 70 · case 13
    await open('/grupos/a')
    await mode.enter()
    await mode.openGroup('/grupos/b')
    expect(path()).toBe('/grupos/b?modo=medicao')
    expect(wrapper.text()).toBe('modo')
    router.back()
    await flushPromises()
    expect(path()).toBe('/grupos/b')
    expect(wrapper.text()).toBe('lista')
  })
})

describe('useMeasureLeaveGuard', () => {
  it('sends what was typed, waits for it and lets go', async () => {
    // Stock-Count 70 · case 14
    await open('/grupos/a')
    await mode.enter()
    commit.mockImplementation(() => tracker.report('x', 'saving'))
    const leaving = mode.exit()
    await flushPromises()
    expect(wrapper.text()).toBe('modo')
    tracker.report('x', 'saved')
    await leaving
    await flushPromises()
    expect(wrapper.text()).toBe('lista')
    expect(guard.confirmLeave.value).toBe(false)
  })

  it('asks when the save did not go through, and "Sair" goes where the person was going', async () => {
    // Stock-Count 70 · case 14
    await open('/grupos/a')
    await mode.enter()
    tracker.report('x', 'error')
    await mode.exit()
    await flushPromises()
    expect(guard.confirmLeave.value).toBe(true)
    expect(wrapper.text()).toBe('modo')
    await guard.leave()
    await flushPromises()
    expect(path()).toBe('/grupos/a')
    // The next way out asks again
    await router.push('/fora')
    expect(guard.confirmLeave.value).toBe(true)
    expect(path()).toBe('/grupos/a')
  })

  it('does not wait for ever, and does not ask about what cannot be saved any more', async () => {
    // Stock-Count 70 · case 14
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    await open('/grupos/a')
    await mode.enter()
    tracker.report('x', 'saving')
    void mode.exit()
    await vi.advanceTimersByTimeAsync(2500)
    expect(guard.confirmLeave.value).toBe(true)

    available.value = false
    await router.push('/fora')
    expect(path()).toBe('/fora')
  })

  it('in the list a new tab of the same group does not ask, and another group does', async () => {
    // Stock-Count 41, kept
    await open('/grupos/a')
    tracker.report('x', 'dirty')
    await router.push('/grupos/a?aba=pendentes')
    expect(path()).toBe('/grupos/a?aba=pendentes')
    await router.push('/grupos/b')
    expect(path()).toBe('/grupos/a?aba=pendentes')
    expect(guard.confirmLeave.value).toBe(true)
  })
})
