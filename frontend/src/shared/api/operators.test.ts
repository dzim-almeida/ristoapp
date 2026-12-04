import { afterEach, describe, expect, it, vi } from 'vitest'

import { deviceHttp } from './device'
import { operatorsService } from './operators'

afterEach(() => vi.restoreAllMocks())

describe('operatorsService', () => {
  it('reads the cooks from the envelope of GET /operators', async () => {
    // case 28
    const get = vi.spyOn(deviceHttp, 'get').mockResolvedValue({
      data: { success: true, data: [{ id: '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c', name: 'Marcos Silva' }] },
    })

    await expect(operatorsService.listOperators()).resolves.toEqual([{ id: '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c', name: 'Marcos Silva' }])
    expect(get).toHaveBeenCalledWith('/operators')
  })

  it('refuses a cook without a name', async () => {
    vi.spyOn(deviceHttp, 'get').mockResolvedValue({ data: { success: true, data: [{ id: '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c', name: '' }] } })
    await expect(operatorsService.listOperators()).rejects.toThrow()
  })
})
