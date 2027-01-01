import { expect, it } from 'vitest'

import { ROUTES } from '../constants'
import { withSetup } from '../test-support/test-utils'
import { useRouteTarget } from './useRouteTarget'

it('leads only to a route that exists', async () => {
  const { api: target } = await withSetup(useRouteTarget, { routes: [ROUTES.item] })

  expect(target(ROUTES.item, { params: { itemId: 'item-1' } })).toEqual({ name: 'estoque-insumo', params: { itemId: 'item-1' } })
  expect(target(ROUTES.supplier, { params: { supplierId: 'x' } })).toBeNull()
})
