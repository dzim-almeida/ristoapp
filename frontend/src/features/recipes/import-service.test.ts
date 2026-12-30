import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { toApiError } from '@/shared/api/errors'
import { configureSession } from '@/shared/api/session'

import { recipeImportService } from './import-service'
import { PREVIEW, RESULT } from './views/import-recipes.fixture'

const mock = new MockAdapter(http)
const prefix = '/recipes/recipes/import'
const file = new File(['content'], 'fichas.xlsx')
const ok = (data: unknown) => ({ success: true, data })

beforeEach(() => {
  configureSession({
    getAccessToken: () => null,
    refreshSession: () => Promise.reject(new Error('no refresh in these tests')),
    onSessionExpired: () => {},
  })
})
afterEach(() => mock.reset())

const sent = (index: number) => [...(mock.history.post[index]!.data as FormData).entries()].map(([name, value]) => [name, value instanceof File ? value.name : value])

describe('recipeImportService (Tech-spec 29 §5)', () => {
  it('sends the file alone to the preview, and the hash and the ids to the confirmation (cases 7 and 10)', async () => {
    mock.onPost(`${prefix}/preview`).reply(200, ok(PREVIEW))
    mock.onPost(`${prefix}/confirm`).reply(201, ok(RESULT))

    expect(await recipeImportService.preview(file)).toEqual(PREVIEW)
    expect(await recipeImportService.confirm(file, 'abc', [1, 3])).toEqual(RESULT)

    expect(sent(0)).toEqual([['file', 'fichas.xlsx']])
    expect(sent(1)).toEqual([['file', 'fichas.xlsx'], ['file_hash', 'abc'], ['ids', '[1,3]']])
    expect(mock.history.post.map((request) => request.timeout)).toEqual([60_000, 120_000])
  })

  it('accepts every nullable field as null (case 8)', async () => {
    const [production, dish] = [PREVIEW.productions[0]!, PREVIEW.dishes[0]!]
    const data = {
      ...PREVIEW,
      productions: [
        {
          ...production, category: null, existing: null, yield_quantity: null, control_unit: null, portions: null,
          labor_cost: null, losses_cost: null, min_stock: null, max_stock: null,
          errors: [{ sheet: 'Produções', lines: [5], field: null, message: 'x' }],
        },
      ],
      dishes: [
        { ...dish, category: null, batch_dishes: null, menu_price: null, markup: null, labor_cost: null, additional_costs: null },
      ],
    }
    mock.onPost(`${prefix}/preview`).reply(200, ok(data))

    expect(await recipeImportService.preview(file)).toEqual(data)
  })

  it('refuses an answer outside the contract (case 9)', async () => {
    mock.onPost(`${prefix}/preview`).reply(200, ok({ ...PREVIEW, dishes: [{ id: 1 }] }))

    const error = await recipeImportService.preview(file).catch((cause: unknown) => toApiError(cause))

    expect(error).toMatchObject({ code: 'INVALID_RESPONSE' })
  })

  it('downloads the template (case 11)', async () => {
    const blob = new Blob(['xlsx'])
    mock.onGet(`${prefix}/template`).reply(200, blob)

    expect(await recipeImportService.template()).toBe(blob)
    expect(mock.history.get[0]!.responseType).toBe('blob')
  })

  it('reads a confirmation with nothing pending (case 12)', async () => {
    const empty = { ...RESULT, pending_limits: [], pending_costs: [] }
    mock.onPost(`${prefix}/confirm`).reply(201, ok(empty))

    expect(await recipeImportService.confirm(file, 'abc', [1])).toEqual(empty)
  })
})
