import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { authService } from '../service'
import { useAuthStore } from '../store'
import SessionPreviewView from './SessionPreviewView.vue'

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  vi.restoreAllMocks()
})

function mountWithSession() {
  const auth = useAuthStore()
  auth.setSession({
    access_token: 'access-1',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'c@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Bistrô Bella', role: 'admin' },
  })
  return { auth, wrapper: mount(SessionPreviewView) }
}

describe('SessionPreviewView', () => {
  it('shows who is logged in, where and with which role', () => {
    const { wrapper } = mountWithSession()

    expect(wrapper.text()).toContain('Carlos André')
    expect(wrapper.text()).toContain('Bistrô Bella')
    expect(wrapper.text()).toContain('Administrador')
  })

  it('logs out on "Sair"', async () => {
    // case 26
    const logout = vi.spyOn(authService, 'logout').mockResolvedValue()
    const { auth, wrapper } = mountWithSession()

    await wrapper.get('button').trigger('click')
    await flushPromises()

    expect(logout).toHaveBeenCalledOnce()
    expect(auth.status).toBe('anonymous')
  })
})
