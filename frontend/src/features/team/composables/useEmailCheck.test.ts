import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { teamService } from '../service'
import { useEmailCheck } from './useEmailCheck'

function setup(initial = '') {
  const email = ref(initial)
  let api!: ReturnType<typeof useEmailCheck>
  const queryClient = new QueryClient()
  mount(
    defineComponent({
      setup() {
        api = useEmailCheck(email)
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { email, api }
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useEmailCheck', () => {
  it('asks nothing while the e-mail is incomplete', async () => {
    // case 07
    const check = vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    const { email, api } = setup()

    email.value = 'fe'
    await vi.advanceTimersByTimeAsync(1000)

    expect(check).not.toHaveBeenCalled()
    expect(api.state.value).toBe('idle')
  })

  it('waits 400 ms after the last key, then asks once with the normalized e-mail', async () => {
    // cases 08 and 09
    const check = vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    const { email, api } = setup()

    email.value = '  Fernanda.Santos@Exemplo.com '
    await vi.advanceTimersByTimeAsync(399)
    expect(check).not.toHaveBeenCalled()

    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()

    expect(check).toHaveBeenCalledTimes(1)
    expect(check).toHaveBeenCalledWith('fernanda.santos@exemplo.com', expect.objectContaining({ signal: expect.any(AbortSignal) }))
    expect(api.state.value).toBe('available')
  })

  it('cancels the request of the previous e-mail and shows only the last answer', async () => {
    // case 10
    const signals: AbortSignal[] = []
    vi.spyOn(teamService, 'checkEmail').mockImplementation((address, options) => {
      signals.push(options!.signal!)
      // The first answer would come late and say "already member"
      return address === 'ana@exemplo.com'
        ? new Promise((resolve) => setTimeout(() => resolve('already_member'), 5000))
        : Promise.resolve('available')
    })
    const { email, api } = setup()

    email.value = 'ana@exemplo.com'
    await vi.advanceTimersByTimeAsync(400)
    expect(api.state.value).toBe('checking')

    email.value = 'bia@exemplo.com'
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()

    expect(signals[0]!.aborted).toBe(true)
    expect(api.state.value).toBe('available')

    await vi.advanceTimersByTimeAsync(5000)
    expect(api.state.value).toBe('available')
  })

  it('forgets the last answer as soon as the e-mail changes', async () => {
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('email_in_use')
    const { email, api } = setup()

    email.value = 'ana@exemplo.com'
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    expect(api.state.value).toBe('email_in_use')

    // The answer was about the old e-mail: it must not block the corrected one
    email.value = 'ana@exemplo.co'
    expect(api.state.value).toBe('idle')
  })

  it.each(['already_member', 'email_in_use'] as const)('blocks the submit on %s', async (status) => {
    // cases 12 and 13
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue(status)
    const { email, api } = setup()

    email.value = 'ana@exemplo.com'
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()

    expect(api.state.value).toBe(status)
    expect(api.blocked.value).toBe(true)
    expect(api.error.value).toBe(
      status === 'already_member' ? 'Este e-mail já faz parte da sua equipe.' : 'Este e-mail já está em uso no RistoApp.',
    )
  })

  it('becomes "unknown" on a network error and lets the submit go', async () => {
    // case 14
    vi.spyOn(teamService, 'checkEmail').mockRejectedValue(new Error('Network Error'))
    const { email, api } = setup()

    email.value = 'ana@exemplo.com'
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()

    expect(api.state.value).toBe('unknown')
    expect(api.blocked.value).toBe(false)
    expect(api.error.value).toBeNull()
  })
})
