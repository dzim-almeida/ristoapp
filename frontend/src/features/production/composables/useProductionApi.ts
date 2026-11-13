import { inject } from 'vue'
import { routeLocationKey } from 'vue-router'

import { DEVICE_RECIPE_ROUTE_NAME, RECIPE_ROUTE_NAME } from '../constants'
import { deviceProductionService } from '../device/service'
import { deviceRouteName } from '../route'
import { productionService, type ProductionService } from '../service'

/**
 * The app or the shared device, from the route (Production 19): which service reads and writes,
 * the cache keys (the device's apart from the app's) and the route names the links use. The
 * device opens no user session: who writes is chosen in each dialog (decisions 47 and 50).
 */
export function useProductionApi() {
  // inject, not useRoute(): a part mounted without a router (a dialog in a test) is the app
  const route = inject(routeLocationKey, null)
  const device = route?.matched.some((record) => record.meta.device) ?? false

  return {
    device,
    api: (device ? deviceProductionService : productionService) as ProductionService,
    /** The cache key of the area: the device and the app never share answers. */
    key: <T extends readonly unknown[]>(key: T): readonly unknown[] => (device ? ['device', ...key] : key),
    /** The route of the same page in the area (the links of the views and tables). */
    routeName: (name: string): string => {
      if (!device) return name
      return name === RECIPE_ROUTE_NAME ? DEVICE_RECIPE_ROUTE_NAME : deviceRouteName(name)
    },
  }
}
