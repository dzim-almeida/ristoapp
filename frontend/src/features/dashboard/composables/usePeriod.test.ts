import { flushPromises } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { withSetup } from '../test-support/test-utils'
import { usePeriod } from './usePeriod'

describe('usePeriod', () => {
  it('writes the month with replace, keeps the other filters and drops the group and the page', async () => {
    // Dashboard 07 · case 05
    const { api, router } = await withSetup(usePeriod, { path: '/painel/insumos?periodo=ano&ano=2026&busca=file&grupo=3fa85f64-5717-4562-b3fc-2c963f66afa6&pagina=3' })
    const [replace, push] = [vi.spyOn(router, 'replace'), vi.spyOn(router, 'push')]
    expect(api.period.value).toEqual({ period: 'year', year: 2026 })

    await api.select({ period: 'month', month: '2026-11' })

    expect(router.currentRoute.value.query).toEqual({ busca: 'file', periodo: 'mes', mes: '2026-11' })
    expect(api.period.value).toEqual({ period: 'month', month: '2026-11' })
    expect(replace).toHaveBeenCalledOnce()
    expect(push).not.toHaveBeenCalled()
  })

  it('drops from the URL only a period the API refuses', async () => {
    // case 06
    const { api, router } = await withSetup(usePeriod, { path: '/painel?periodo=mes&mes=2026-11&busca=file' })

    api.dropRefused(new ApiError(0, 'NETWORK_ERROR', 'x'))
    await flushPromises()
    expect(api.period.value).toEqual({ period: 'month', month: '2026-11' })

    api.dropRefused(new ApiError(404, 'PERIOD_COUNT_NOT_FOUND', 'x'))
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ busca: 'file' })
    expect(api.period.value).toBeNull()
  })

  it('does not write the URL again when there is no period to drop', async () => {
    const { api, router } = await withSetup(usePeriod, { path: '/painel?pagina=2' })
    const replace = vi.spyOn(router, 'replace')

    api.dropRefused(new ApiError(422, 'PERIOD_INVALID', 'x'))

    expect(replace).not.toHaveBeenCalled()
  })
})
