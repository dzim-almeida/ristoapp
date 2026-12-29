import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { AxiosError, AxiosHeaders } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, defineComponent, h } from 'vue'

import { GROUP_CMV_FAILED_NOTICE, GROUP_CMV_FORBIDDEN_NOTICE, GROUP_GONE_NOTICE } from '../constants'
import { inventoryService } from '../service'
import type { Group } from '../types'
import { useGroupCmv } from './useGroupCmv'

const GROUP: Group = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Secos',
  is_system: false,
  counts_in_cmv: false,
  category_count: 1,
  item_count: 2,
  created_at: '2026-12-12T13:00:00Z',
  updated_at: '2026-12-12T13:00:00Z',
}

function apiError(status: number, code: string, message: string): AxiosError {
  const headers = new AxiosHeaders()
  return new AxiosError(message, 'ERR', undefined, undefined, {
    status,
    statusText: '',
    headers,
    config: { headers },
    data: { success: false, error: { code, message, field: null, details: [] } },
  })
}

/** Runs the composable inside an app with the query client, as the views do. */
function setup() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  let api!: ReturnType<typeof useGroupCmv>
  const app = createApp(
    defineComponent({
      setup() {
        api = useGroupCmv()
        return () => h('div')
      },
    }),
  )
  app.use(VueQueryPlugin, { queryClient: client })
  app.mount(document.createElement('div'))
  return { api, client, app }
}

afterEach(() => vi.restoreAllMocks())

describe('useGroupCmv', () => {
  it.each([
    [false, 'Secos saiu do CMV.'],
    [true, 'Secos agora conta no CMV.'],
  ])('returns the group and the notice when the value is %s', async (value, notice) => {
    const saved = { ...GROUP, counts_in_cmv: value }
    const spy = vi.spyOn(inventoryService, 'setGroupCmv').mockResolvedValue(saved)
    const { api, client, app } = setup()
    const invalidate = vi.spyOn(client, 'invalidateQueries')

    const outcome = await api.set(GROUP, value)

    expect(spy).toHaveBeenCalledWith(GROUP.id, value)
    expect(outcome).toEqual({ ok: true, group: saved, notice })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
    app.unmount()
  })

  it.each([
    ['404', apiError(404, 'GROUP_NOT_FOUND', 'x'), true, GROUP_GONE_NOTICE],
    ['403', apiError(403, 'FORBIDDEN_ROLE', 'x'), false, GROUP_CMV_FORBIDDEN_NOTICE],
    ['network', new AxiosError('Network Error'), false, GROUP_CMV_FAILED_NOTICE],
  ])('turns a %s into the notice of the spec', async (_name, error, gone, notice) => {
    // case 12
    vi.spyOn(inventoryService, 'setGroupCmv').mockRejectedValue(error)
    const { api, app } = setup()

    expect(await api.set(GROUP, false)).toEqual({ ok: false, gone, notice })
    app.unmount()
  })

  it('has the texts of the spec', () => {
    expect(GROUP_CMV_FORBIDDEN_NOTICE).toBe('Você não pode fazer esta ação.')
    expect(GROUP_CMV_FAILED_NOTICE).toBe('Não foi possível salvar. Tente novamente.')
  })
})
